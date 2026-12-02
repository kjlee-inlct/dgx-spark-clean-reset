"""Bind fresh, explicitly selected observations to a reviewed intent. No apply."""
import datetime
from pathlib import Path
import stat
import reset_plan as rp
from core import wizard_evidence as ev

def candidates(intent):
    """Enumerate the exact paths recorded in selected root metadata, largest first."""
    rows={}
    for root in intent.get("host_targets",[]):
        for item in root.get("evidence",{}).get("file_identities",[]):
            for path in item.get("paths",[]):
                if not Path(path).is_absolute() or Path(root["path"]) not in Path(path).parents: continue
                if path not in rows:
                    rows[path]={"path":path,"bytes":item["bytes"],"device":item["device"],"inode":item["inode"],
                                "mtime_ns":item.get("mtime_ns"),"roots":[]}
                r=rows[path]
                if (r["device"],r["inode"],r["bytes"],r["mtime_ns"])!=(item["device"],item["inode"],item["bytes"],item.get("mtime_ns")):
                    r["conflict"]=True
                if root["path"] not in r["roots"]: r["roots"].append(root["path"])
    return sorted(rows.values(),key=lambda x:(-x["bytes"],x["path"]))

def candidate_identity(row):
    return [row["device"],row["inode"],row["bytes"],row.get("mtime_ns")]

def candidate_page(rows,query="",limit=50):
    if limit<1 or limit>100: raise ValueError("invalid candidate display limit")
    matches=[r for r in rows if query.lower() in r["path"].lower()]
    return matches[:limit],len(matches)

def exact_identity(raw):
    p=Path(raw)
    if not p.is_absolute() or p.resolve()!=p: raise ValueError("canonical absolute file required")
    s=p.lstat()
    if not stat.S_ISREG(s.st_mode): raise ValueError("regular file required")
    return [s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns]

def target_result(row,observations,privileged=None):
    """Match observations to freshly read identity; never treat no matches as absence."""
    path=row["path"]
    before=ev.safe_call(exact_identity,path)
    entries=[]
    for source,doc in (("ordinary",observations),("privileged",privileged)):
        if not doc: continue
        found=[x.get("evidence",{}) for x in doc.get("targets",[]) if x.get("path")==path]
        if len(found)!=1:
            entries.append({"source":source,"status":"UNVERIFIED","reason":"MISSING_OR_AMBIGUOUS_TARGET"})
            continue
        e=found[0]
        mapping=e.get("mapping",{})
        lsof=e.get("lsof",{})
        current_identity=e.get("identity")
        match=isinstance(before,list) and current_identity==before and before[:3]==[row["device"],row["inode"],row["bytes"]] and not row.get("conflict")
        used=bool(mapping.get("matches") or mapping.get("fd_matches") or lsof.get("pids") or e.get("status")=="IN_USE_OBSERVED")
        errors=len(mapping.get("errors",[]))+len(e.get("namespaces",{}).get("errors",[]))
        if not match or e.get("status")=="TARGET_DRIFT": status="IDENTITY_UNVERIFIED"
        elif used: status="IN_USE_OBSERVED"
        elif e.get("status")!="NOT_OBSERVED": status="UNVERIFIED"
        elif errors or lsof.get("status")!="NOT_OBSERVED" or e.get("containers",{}).get("status")!="OBSERVED": status="PARTIAL"
        else: status="NO_USE_OBSERVED_IN_VISIBLE_SCOPE"
        entries.append({"source":source,"status":status,"identity_match":match,"effective_uid":doc.get("effective_uid"),
                        "map_count":len(mapping.get("matches",[])),"fd_count":len(mapping.get("fd_matches",[])),
                        "lsof":lsof,"errors":errors})
    if ev.safe_call(exact_identity,path)!=before:
        entries.append({"source":"final_stat","status":"IDENTITY_UNVERIFIED"})
    return {"path":path,"identity":before,"roots":row.get("roots",[]),"observations":entries,
            "writer_fence":"UNVERIFIED","authorization":"BLOCKED"}

def collect(intent,config,selection,privileged=False,source=None,mode=None):
    if intent.get("kind")!="CLEANUP_INTENT_REVIEW" or intent.get("mode") not in ("custom","docker-only"):
        raise ValueError("select an existing cleanup intent")
    if mode is not None and intent.get("mode")!=mode: raise ValueError("intent mode mismatch")
    fresh=ev.compare_intent(intent,config)
    available={r["path"]:r for r in candidates(fresh)}
    original={r["path"]:r for r in candidates(intent)}
    if len(selection)!=len(set(selection)) or any(p not in original or p not in available for p in selection):
        raise ValueError("selection absent from original or fresh intent metadata")
    normal=ev.target_report(selection) if selection else None
    elevated=ev.safe_call(ev.elevated_target_report,selection) if selection and privileged else None
    targets=[]
    for p in selection:
        old,new=original[p],available[p]
        row=target_result(new,normal,elevated)
        old_id,new_id=candidate_identity(old),candidate_identity(new)
        if old.get("conflict") or new.get("conflict") or old_id[:3]!=new_id[:3] or (old_id[3] is not None and new_id[3] is not None and old_id[3]!=new_id[3]):
            status="CHANGED"
        elif None in old_id or None in new_id: status="INCOMPLETE_PRIOR_IDENTITY"
        else: status="METADATA_MATCH"
        row["prior_identity_status"]=status
        row["prior_metadata_identity"]=old_id
        row["fresh_metadata_identity"]=new_id
        targets.append(row)
    checks={
        "intent_policy":"MATCHED",
        "daemon":"MATCHED" if fresh.get("daemon_match") else "UNVERIFIED",
        "resource_review":"BLOCKERS_PRESENT" if fresh.get("blockers") else "NO_BLOCKERS_OBSERVED",
        "selected_file_observations":"OBSERVED" if targets else "NOT_RUN",
        "selected_file_prior_identity":"REVIEW_REQUIRED" if any(x["prior_identity_status"]!="METADATA_MATCH" for x in targets) else ("METADATA_MATCH" if targets else "NOT_RUN"),
        "global_writer_fence":"UNVERIFIED",
        "backup_restore":"PENDING_AUXILIARY_REVIEW",
        "discard_execution_contract":"NOT_ACCEPTED",
        "physical_reclaim":"NOT_MEASURED"
    }
    return {"schema":1,"kind":"FIELD_EVIDENCE_REVIEW","captured_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "intent_digest":rp.digest(intent),"source":source,"fresh_intent":fresh,"target_reviews":targets,
            "ordinary":normal,"privileged":elevated,"checks":checks,"authorization":"BLOCKED",
            "execution_plan":False,"note":"Local review only; no evidence is an execution token. No cleanup performed."}

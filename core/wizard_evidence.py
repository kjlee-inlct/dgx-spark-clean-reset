"""Wizard read-only evidence collection. Never grants deletion permission."""
from collections import Counter
import datetime
import errno
import hashlib
import os
from pathlib import Path
import re
import stat
import sys
import subprocess
import json
import contextlib
import io
import uuid
import manager as m
import reset_plan as rp
from analyzers import storage_discovery as sd, namespace_analyzer as ns, system_analyzer as sa
from cleanup import cache_cleanup
from core import inventory, compact_report
from recovery import docker_recreate

def report_dir():
    p=m.ROOT/"reports"
    p.mkdir(mode=0o700,exist_ok=True)
    if p.is_symlink() or not p.is_dir() or p.stat().st_uid!=os.getuid():
        raise ValueError("unsafe reports directory")
    return p

def save_report(label,data):
    p=report_dir()/(label+"-"+datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"-"+uuid.uuid4().hex[:8]+".json")
    rp.save(p,compact_report.compact(data))
    with p.open("rb") as f: digest=hashlib.file_digest(f,"sha256").hexdigest()
    sidecar=p.with_suffix(p.suffix+".sha256")
    fd=os.open(sidecar,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w") as stream: stream.write(digest+"\n")
    print("Saved local report:",p,"SHA256:",digest)
    print("Reports may contain private information; do not share raw reports.")
    return p

def load_report(path):
    """Read JSON once and compare an optional locally captured hash."""
    p=Path(path).absolute()
    if p.resolve()!=p or not p.is_file(): raise ValueError("canonical report file required")
    fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd,"rb") as stream: raw=stream.read()
    digest=hashlib.sha256(raw).hexdigest()
    sidecar=p.with_suffix(p.suffix+".sha256")
    status="NO_RECORDED_HASH"
    if sidecar.exists() or sidecar.is_symlink():
        if sidecar.is_symlink() or not sidecar.is_file(): raise ValueError("unsafe report checksum")
        expected=sidecar.read_text().strip()
        if expected!=digest: raise ValueError("report checksum mismatch")
        status="LOCAL_HASH_MATCH"
    doc=compact_report.strict_json(raw)
    if compact_report.is_compact(doc) and status!="LOCAL_HASH_MATCH":
        raise ValueError("compact report requires checksum")
    return compact_report.resolve(doc),{"path":str(p),"file_sha256":digest,"integrity":status}

def summarize(data):
    """Short, actionable terminal summary. Full private evidence stays in the report."""
    if not isinstance(data,dict): return {"rows":len(data) if isinstance(data,list) else None}
    out={k:(len(v) if isinstance(v,(list,dict)) else v) for k,v in data.items() if k not in ("output","value")}
    if "docker_review" in data:
        out["docker_status_counts"]=dict(Counter(r.get("cleanup_status","UNKNOWN") for r in data["docker_review"]))
    if isinstance(data.get("allocation"),dict): out["allocation"]=data["allocation"]
    if data.get("kind")=="FIELD_EVIDENCE_REVIEW":
        out["checks"]=data.get("checks",{})
        out["target_reviews"]=[{"path":r["path"],"prior_identity_status":r.get("prior_identity_status"),
            "observations":r.get("observations",[]),"writer_fence":r.get("writer_fence")}
            for r in data.get("target_reviews",[])[:20]]
        out["fresh_blockers"]=data.get("fresh_intent",{}).get("blockers",[])[:20]
    if isinstance(data.get("blockers"),list): out["blockers"]=data["blockers"][:20]
    if isinstance(data.get("targets"),list):
        summaries=[]
        for row in data["targets"][:20]:
            if "details" in row and "unit" in row:
                summaries.append({"unit":row["unit"],"scope":row.get("scope"),"class":row.get("class"),
                    "details":row["details"]})
            elif "evidence" in row:
                e=row["evidence"]; maps=e.get("mapping",{}); ns=e.get("namespaces",{})
                summaries.append({"path":row.get("path"),"status":e.get("status"),"identity":e.get("identity"),
                    "maps":len(maps.get("matches",[])),"fd":len(maps.get("fd_matches",[])),
                    "pids_seen":maps.get("pids_seen"),"maps_pids_read":maps.get("maps_pids_read"),
                    "fd_pids_read_without_errors":maps.get("fd_pids_read_without_errors"),
                    "namespace_pids_read":ns.get("pids_read"),"namespace_pids_seen":ns.get("pids_seen"),
                    "errors":maps.get("error_counts",{}),"lsof_status":e.get("lsof",{}).get("status"),
                    "lsof_pids":e.get("lsof",{}).get("pids",[]),"complete":e.get("complete")})
            else:
                inv=row.get("inventory",{}); recovery=row.get("recovery",{})
                summaries.append({"target":inv.get("target",row.get("target")),"name":inv.get("name"),
                    "class":inv.get("class"),"protection_reasons":inv.get("protection_reasons",[]),
                    "recovery_status":recovery.get("status"),"blockers":recovery.get("blockers",[])})
        out["target_summary"]=summaries
    if isinstance(data.get("roots"),list):
        out["root_summary"]=[{"path":r["path"],"allocated":r.get("tree",{}).get("allocated_bytes_unique"),
            "files":r.get("tree",{}).get("unique_regular_files"),"errors":len(r.get("tree",{}).get("errors",[])),
            "truncated":r.get("tree",{}).get("truncated")} for r in data["roots"][:20]]
    if isinstance(data.get("candidates"),list):
        out["candidate_summary"]=[{k:r.get(k) for k in ("path","bytes","status")} for r in data["candidates"][:20]]
    if isinstance(data.get("conda"),dict): out["conda_status"]=data["conda"].get("status")
    if isinstance(data.get("python"),dict): out["python_candidates"]=len(data["python"].get("candidates",[]))
    if isinstance(data.get("services"),dict):
        out["service_counts"]={scope:dict(Counter(r.get("class","UNKNOWN") for r in group.get("units",{}).get("candidates",[]))) for scope,group in data["services"].items()}
    if all(k in data for k in ("data","model","settings","manual")):
        out["backup_status"]={k:(v.get("status","MANIFEST_OBSERVED") if isinstance(v,dict) else "DIGEST_OBSERVED") for k,v in ((k,data[k]) for k in ("data","model","settings","manual"))}
    # Every bounded preview declares its omissions; aggregate the entire selection.
    for source,key in (("targets","target_summary"),("roots","root_summary"),
                       ("candidates","candidate_summary"),("target_reviews","target_reviews"),
                       ("blockers","blockers")):
        if isinstance(data.get(source),list) and isinstance(out.get(key),list):
            total=len(data[source]); shown=len(out[key])
            out[key+"_coverage"]={"total":total,"shown":shown,"omitted":total-shown}
    if isinstance(data.get("targets"),list):
        evidence=[r["evidence"] for r in data["targets"] if isinstance(r.get("evidence"),dict)]
        if evidence:
            out["all_target_status_counts"]=dict(Counter(e.get("status","UNVERIFIED") for e in evidence))
            out["all_target_coverage"]={"total":len(data["targets"]),"evidence_rows":len(evidence),
                "complete":sum(e.get("complete") is True for e in evidence)}
            out["target_match_counts"]={"maps":sum(len(e.get("mapping",{}).get("matches",[])) for e in evidence),
                "fd":sum(len(e.get("mapping",{}).get("fd_matches",[])) for e in evidence),
                "note":"Per-path counts; hardlinks may repeat the same observation."}
    if isinstance(data.get("shared_scan"),dict):
        out["shared_scan"]=data["shared_scan"]
    if isinstance(data.get("observation_coverage"),dict):
        out["observation_coverage"]=data["observation_coverage"]
    if "fresh_blockers" in out:
        total=len(data.get("fresh_intent",{}).get("blockers",[]))
        shown=len(out["fresh_blockers"])
        out["fresh_blockers_coverage"]={"total":total,"shown":shown,"omitted":total-shown}
    return out

def error_record(exc):
    return {"status":"UNVERIFIED","errno":getattr(exc,"errno",None),"error":str(exc)}

def safe_call(fn,*args):
    try: return fn(*args)
    except Exception as exc: return error_record(exc)

def selections(value,count):
    """Exact positive indexes, duplicates rejected."""
    nums=[int(x) for x in value.replace(","," ").split()]
    if not nums or len(set(nums))!=len(nums) or any(n<1 or n>count for n in nums):
        raise ValueError("invalid selection")
    return [n-1 for n in nums]

def choose(rows,label,format_row,optional=False,single=False):
    if not rows: print("No candidates"); return []
    for i,row in enumerate(rows,1): print(i,format_row(row))
    while True:
        hint="one listed number, blank cancels" if single else "space/comma separated, blank cancels"
        value=input(label+" ("+hint+"): ").strip()
        if not value: return []
        try:
            if single and not value.isdecimal(): raise ValueError("select one")
            indexes=selections(value,len(rows))
            if single and len(indexes)!=1: raise ValueError("select one")
            return [rows[i] for i in indexes]
        except ValueError:
            print("Invalid selection; enter exactly one listed number." if single else "Invalid selection; enter listed numbers.")

def root_choices(home,docker):
    """Offer known roots and model-looking bind sources; no automatic mount traversal."""
    home=Path(home)
    choices={}
    def add(p,source):
        p=Path(p)
        if p.is_absolute():
            choices.setdefault(str(p),[]).append(source)
    for p in sd.roots(home): add(p,"default/environment")
    for p in (home/".cache/huggingface/hub",home/".cache/blazux-orcarouter/recipe-views"):
        add(p,"known AI layout")
    workspace=home/"Workspace"/"llm"
    if workspace.is_dir() and workspace.resolve()==workspace:
        for repo in sorted(workspace.iterdir()):
            if repo.is_dir() and not repo.is_symlink():
                for leaf in ("hf-cache","recipe-views"):
                    p=repo/leaf
                    if p.exists() or p.is_symlink(): add(p,"workspace AI layout")
    for c in docker.get("containers",[]):
        for mount in c.get("mounts",[]):
            source=mount.get("Source")
            if mount.get("Type")=="bind" and source and re.search(r"model|huggingface|hf-cache|recipe-views|vllm",source+" "+str(mount.get("Destination","")),re.I):
                add(source,"Docker bind: "+str(c.get("name")))
    return [{"path":p,"provenance":v,"presence":presence(Path(p))} for p,v in sorted(choices.items())]

def presence(p):
    try:
        s=p.lstat()
        return "SYMLINK" if stat.S_ISLNK(s.st_mode) else "PRESENT"
    except FileNotFoundError: return "MISSING"
    except OSError: return "UNVERIFIED"

def git_scope(path,ancestors):
    """Read index membership without running repository hooks or changing the index."""
    out=[]
    for ancestor in ancestors:
        repo=Path(ancestor)
        if repo==path:
            relative="."
        else:
            relative=str(path.relative_to(repo))
        env={k:v for k,v in os.environ.items() if not k.startswith("GIT_")}
        env["GIT_OPTIONAL_LOCKS"]="0"
        try:
            base=["git","-c","core.fsmonitor=false","-c","core.untrackedCache=false","-C",str(repo)]
            result=subprocess.run(base+["ls-files","--stage","-z","--",relative],env=env,
                                  capture_output=True,timeout=30,check=True)
            entries=[x for x in result.stdout.split(b"\0") if x]
            out.append({"repository":str(repo),"relative":relative,"tracked_index_entries":len(entries),
                        "index_digest":hashlib.sha256(result.stdout).hexdigest(),"status":"OBSERVED",
                        "note":"Zero tracked entries is not deletion permission; uncommitted/ignored data remains protected."})
        except Exception as exc: out.append({"repository":str(repo),**error_record(exc)})
    return out

def tree_evidence(raw,limit=100000):
    """Bounded metadata-only tree walk; no links, nested mounts or Git metadata traversal."""
    p=Path(raw)
    if not p.is_absolute() or p.resolve()!=p: raise ValueError("canonical absolute path required")
    root=p.lstat()
    if not stat.S_ISDIR(root.st_mode): raise ValueError("directory required")
    mounts=set()
    for line in Path("/proc/self/mountinfo").read_text().splitlines():
        fields=line.split()
        if len(fields)<6: raise ValueError("invalid mountinfo")
        mounts.add(Path(re.sub(r"\\([0-7]{3})",lambda x:chr(int(x.group(1),8)),fields[4])))
    errors=[]; boundaries=[]; links=[]; inodes={}; visited=0; truncated=False
    fingerprint=hashlib.sha256()
    git_ancestors=[str(x) for x in (p,*p.parents) if os.path.lexists(x/".git")]
    if p in mounts: boundaries.append({"path":str(p),"kind":"ROOT_MOUNT"})
    def onerror(e): errors.append(error_record(e))
    for base,dirs,names in os.walk(p,followlinks=False,onerror=onerror):
        dirs.sort()
        for name in sorted(dirs+names):
            if visited>=limit: truncated=True; break
            visited+=1; x=Path(base)/name
            try:
                s=x.lstat()
                fingerprint.update(repr((str(x.relative_to(p)),s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_blocks,s.st_nlink,s.st_mtime_ns)).encode())
                if name==".git" or x in mounts or s.st_dev!=root.st_dev:
                    boundaries.append({"path":str(x),"kind":"GIT_OR_MOUNT"})
                    if name in dirs: dirs.remove(name)
                elif stat.S_ISLNK(s.st_mode):
                    link=os.readlink(x)
                    fingerprint.update(link.encode())
                    links.append({"path":str(x),"target":link})
                    if name in dirs: dirs.remove(name)
                elif stat.S_ISREG(s.st_mode):
                    key=(s.st_dev,s.st_ino)
                    row=inodes.setdefault(key,{"bytes":s.st_size,"allocated":s.st_blocks*512,"nlink":s.st_nlink,"seen":0,"path":str(x),"device":s.st_dev,"inode":s.st_ino,"mtime_ns":s.st_mtime_ns,"paths":[]})
                    row["seen"]+=1
                    row["paths"].append(str(x))
                    if (row["bytes"],row["allocated"],row["nlink"],row["mtime_ns"])!=(s.st_size,s.st_blocks*512,s.st_nlink,s.st_mtime_ns):
                        errors.append({"status":"UNVERIFIED","error":"inode metadata drift","path":str(x)})
                elif not stat.S_ISDIR(s.st_mode):
                    boundaries.append({"path":str(x),"kind":"SPECIAL"})
            except OSError as exc:
                errors.append(error_record(exc))
                if name in dirs: dirs.remove(name)
        if truncated: break
    after=p.lstat()
    if (root.st_dev,root.st_ino,root.st_mtime_ns)!=(after.st_dev,after.st_ino,after.st_mtime_ns):
        errors.append({"status":"UNVERIFIED","error":"root changed during scan"})
    shared=[r for r in inodes.values() if r["nlink"]>r["seen"]]
    fs=os.statvfs(p)
    return {"filesystem":{"device":root.st_dev,"available_bytes":fs.f_bavail*fs.f_frsize,
                         "free_bytes":fs.f_bfree*fs.f_frsize},"path":str(p),"identity":[root.st_dev,root.st_ino,root.st_mtime_ns],"visited":visited,
            "metadata_fingerprint":fingerprint.hexdigest(),"file_identities":list(inodes.values()),
            "unique_regular_files":len(inodes),"logical_bytes":sum(r["bytes"] for r in inodes.values()),
            "allocated_bytes_unique":sum(r["allocated"] for r in inodes.values()),
            "outside_link_possible_bytes":sum(r["allocated"] for r in shared),
            "outside_link_candidates":shared,"symlinks":links,"boundaries":boundaries,"git_ancestors":git_ancestors,
            "git_scope":git_scope(p,git_ancestors),"errors":errors,"truncated":truncated,"authorization":"BLOCKED",
            "note":"Per-root observed blocks only, not reclaimable bytes. Overlapping roots cannot be summed. No writer fence."}

def allocation_summary(trees):
    """Deduplicate observed inodes and directory entries across selected roots."""
    identities={}; roots=[]; partial=False; overlap=[]
    for tree in trees:
        if "identity" not in tree: partial=True; continue
        p=Path(tree["path"])
        for old in roots:
            if p==old or p in old.parents or old in p.parents: overlap.append([str(old),str(p)])
        roots.append(p)
        if tree.get("errors") or tree.get("truncated") or tree.get("boundaries"): partial=True
        for row in tree.get("file_identities",[]):
            key=(row["device"],row["inode"])
            current=identities.setdefault(key,{"bytes":row["bytes"],"allocated":row["allocated"],"nlink":row["nlink"],"paths":set()})
            if (current["bytes"],current["allocated"],current["nlink"])!=(row["bytes"],row["allocated"],row["nlink"]): partial=True
            current["paths"].update(row["paths"])
    return {"unique_files":len(identities),"observed_allocated_bytes":sum(x["allocated"] for x in identities.values()),
            "outside_link_possible_bytes":sum(x["allocated"] for x in identities.values() if x["nlink"]>len(x["paths"])),
            "overlapping_roots":overlap,"partial":partial,"reclaimable_bytes":"UNVERIFIED",
            "note":"Metadata snapshot only; external mappings, reflinks, filesystem metadata and races are not excluded."}

def storage_report(paths,docker,limit=10000):
    rows=[]
    for p in paths:
        tree=safe_call(tree_evidence,p)
        # Do not follow a noncanonical root even for the candidate scan.
        discovery=(safe_call(sd.scan,[Path(p)],limit,[r["path"] for r in tree["boundaries"] if r["kind"]=="GIT_OR_MOUNT"]) if "identity" in tree else
                   {"status":"UNVERIFIED","reason":"root validation failed"})
        rows.append({"path":str(p),"discovery":discovery,"tree":tree})
    return {"roots":rows,"docker":docker,"allocation":allocation_summary([r["tree"] for r in rows]),"authorization":"BLOCKED"}

def target_report(paths):
    paths=list(paths)
    if len(paths)>1:
        try: return ns.observe_many(paths)
        except Exception as exc:
            return {"effective_uid":os.geteuid(),"scope":"visible PID namespace",
                    "targets":[{"path":str(p),"evidence":{**error_record(exc),"complete":False,"authorization":"BLOCKED"}} for p in paths],
                    "shared_scan":None,"authorization":"BLOCKED","complete":False}
    return {"effective_uid":os.geteuid(),"scope":"visible PID namespace",
            "captured_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "targets":[{"path":str(p),"evidence":safe_call(ns.observe,p)} for p in paths],
            "authorization":"BLOCKED","complete":False}

def elevated_target_report(paths):
    """Explicit operator opt-in only; fixed read-only Wizard subcommand, no apply."""
    if not paths or any(not Path(p).is_absolute() for p in paths): raise ValueError("absolute target paths required")
    args=["/usr/bin/sudo","--","/usr/bin/python3","-E","-s",str(m.ROOT/"wizard.py"),"namespace-observe","--",*map(str,paths)]
    result=subprocess.run(args,capture_output=True,text=True,timeout=300,check=True)
    doc=json.loads(result.stdout)
    if doc.get("effective_uid")!=0 or doc.get("authorization")!="BLOCKED" or doc.get("complete") is not False:
        raise ValueError("unexpected privileged evidence")
    if [r.get("path") for r in doc.get("targets",[])]!=list(map(str,paths)):
        raise ValueError("privileged target mismatch")
    return doc

def capture_review(fn,*args):
    """Capture read-only legacy review output, retaining failure status."""
    out=io.StringIO()
    try:
        with contextlib.redirect_stdout(out): value=fn(*args)
        return {"status":"PLAN_ONLY","output":out.getvalue(),"value":value,"authorization":"BLOCKED"}
    except Exception as exc:
        return {**error_record(exc),"output":out.getvalue(),"authorization":"BLOCKED"}

def venv_report(home):
    home=Path(home)
    candidates=[home/".venv",home/"venv"]
    for parent in (home/".virtualenvs",home/"Workspace"/"llm"):
        if parent.is_dir() and parent.resolve()==parent:
            for p in sorted(parent.iterdir()):
                if p.is_dir() and not p.is_symlink():
                    candidates.extend([p,p/".venv",p/"venv"])
    rows=[]
    for p in sorted(set(candidates)):
        if p.resolve()==p and (p/"pyvenv.cfg").is_file() and not (p/"pyvenv.cfg").is_symlink():
            rows.append({"path":str(p),"status":"PROTECTED_REVIEW_ONLY"})
    return {"python":sys.executable,"prefix":sys.prefix,"base_prefix":sys.base_prefix,
            "active_venv":os.environ.get("VIRTUAL_ENV"),"candidates":rows,"complete":False,"authorization":"BLOCKED"}

def process_links(cgroup,containers,units,pid):
    """Report independent candidate evidence, never ownership attestation."""
    components=set()
    for line in cgroup.splitlines():
        fields=line.split(":",2)
        if len(fields)!=3 or not fields[0].isdecimal() or not fields[2].startswith("/"):
            continue
        if fields[0]=="0" and fields[1] or fields[0]!="0" and not fields[1]:
            continue
        components.update(part for part in fields[2].split("/") if part)
    matches=[]
    for c in containers:
        target=c.get("target","")
        if not isinstance(target,str) or not re.fullmatch(r"[0-9a-f]{64}",target):
            continue
        bases=[]
        if type(pid) is int and pid>0 and c.get("pid")==pid and c.get("running") is True:
            bases.append("MAIN_PID")
        if target in components or "docker-"+target+".scope" in components:
            bases.append("EXACT_CGROUP_COMPONENT")
        if bases:
            matches.append({"kind":"container","target":target,"basis":"PID_OR_CGROUP",
                            "observed_bases":bases,"ownership":"UNVERIFIED"})
    for name,scope in units:
        if name in components:
            matches.append({"kind":"service","unit":name,"scope":scope,"basis":"CGROUP_COMPONENT",
                            "ownership":"UNVERIFIED"})
    return matches

def process_identity(p):
    """Read independent lifetime and namespace fields without claiming atomicity."""
    return {"start_time":safe_call(ns.pid_start_time,p),
            "pid_namespace":safe_call(os.readlink,p/"ns/pid"),
            "mount_namespace":safe_call(os.readlink,p/"ns/mnt")}


def process_identity_stable(before,after):
    return (before==after and type(before.get("start_time")) is int
            and before["start_time"]>=0
            and all(isinstance(before.get(k),str) and before[k] for k in ("pid_namespace","mount_namespace")))


def recheck_runtime_containers(docker, candidates):
    """Bound reinspection to matched exact IDs; snapshot comparison is not ownership."""
    initial=docker.get("daemon")
    before=safe_call(rp.daemon_identity)
    ids={link["target"] for row in candidates for link in row["links"]
         if link["kind"]=="container"}
    resources={r["target"]:r for r in docker.get("resources",[]) if r["kind"]=="container"}
    results={}
    if not initial or before!=initial:
        return {"status":"UNVERIFIED","reason":"DAEMON_UNAVAILABLE_OR_DRIFT","containers":results}
    for target in sorted(ids):
        old=resources[target]
        fresh=safe_call(inventory.details,"container",target)
        state=fresh.get("State",{})
        if fresh.get("Id")!=target or any(k not in state for k in ("Pid","Running","Restarting")):
            status="UNVERIFIED"
        elif (state["Pid"],state["Running"],state["Restarting"])!=(old.get("pid"),old.get("running"),old.get("restarting")):
            status="DRIFT"
        else:
            status="SNAPSHOT_MATCH_OBSERVED"
        results[target]={"status":status,"ownership":"UNVERIFIED"}
    after=safe_call(rp.daemon_identity)
    if after!=initial:
        for row in results.values(): row["status"]="UNVERIFIED"
        return {"status":"UNVERIFIED","reason":"DAEMON_UNAVAILABLE_OR_DRIFT","containers":results}
    return {"status":"OBSERVED" if docker.get("status")=="OBSERVED" and all(
                r["status"]=="SNAPSHOT_MATCH_OBSERVED" for r in results.values()) else "UNVERIFIED",
            "containers":results,"note":"Separate snapshots; same-PID restart and transient drift not excluded."}


def service_candidate_evidence(cgroup, pid, unit, details):
    """Compare exact unit identity, MainPID and cgroup path boundary."""
    props=details.get("properties",{})
    bases=[]
    if details.get("status")!="OBSERVED" or props.get("Id")!=unit:
        return {"status":"UNVERIFIED","observed_bases":bases,"ownership":"UNVERIFIED"}
    main=props.get("MainPID")
    if type(pid) is int and pid>0 and main==str(pid):
        bases.append("MAIN_PID")
    group=props.get("ControlGroup","")
    if isinstance(group,str) and group.startswith("/") and group!="/" and not group.endswith("/"):
        for line in cgroup.splitlines():
            fields=line.split(":",2)
            if len(fields)!=3 or not fields[0].isdecimal() or not fields[2].startswith("/"):
                continue
            if (fields[0]=="0" and not fields[1]) or (fields[0]!="0" and "name=systemd" in fields[1].split(",")):
                if fields[2]==group or fields[2].startswith(group+"/"):
                    bases.append("CONTROL_GROUP")
                    break
    return {"status":"CANDIDATE_OBSERVED" if bases else "UNVERIFIED","observed_bases":bases,
            "ownership":"UNVERIFIED"}


def recheck_runtime_services(candidates):
    """Inspect only distinct linked units; preserve system/user scope."""
    cache={}
    for row in candidates:
        for link in row["links"]:
            if link["kind"]!="service": continue
            key=(link["unit"],link["scope"])
            if key not in cache: cache[key]=safe_call(sa.unit_details,*key)
            link["service_evidence"]=service_candidate_evidence(
                row["cgroup"].get("value",""),row["pid"],key[0],cache[key])
    return {"units_observed":len(cache),"complete":False,"ownership":"UNVERIFIED",
            "note":"Service properties sampled after process observation; not atomic."}


def runtime_report(config):
    services=sa.services()
    docker=safe_call(inventory.collect_docker,config)
    ai=[]; process_errors=[]
    containers=[r for r in docker.get("resources",[]) if r["kind"]=="container"]
    units=[(r["unit"],scope) for scope,group in services.items() for r in group.get("units",{}).get("candidates",[])]
    for p in Path("/proc").iterdir():
        if not p.name.isdecimal(): continue
        try:
            before=process_identity(p)
            name=(p/"comm").read_text().strip()
            cgroup=sa.read(p/"cgroup")
            links=process_links(cgroup.get("value",""),containers,units,int(p.name))
            after=process_identity(p)
            stable=process_identity_stable(before,after)
            if cgroup.get("status")!="OBSERVED": process_errors.append({"pid":p.name,"source":"cgroup",**cgroup})
            if not stable:
                process_errors.append({"pid":p.name,"source":"process_identity","status":"UNVERIFIED"})
            if links or re.search(r"vllm|ollama|orcarouter|blazux|python|uvicorn",name,re.I):
                ai.append({"pid":int(p.name),"comm":name,"cgroup":cgroup,"links":links,
                           "identity_before":before,"identity_after":after,
                           "identity_status":"OBSERVED_STABLE" if stable else "UNVERIFIED",
                           "ownership":"UNVERIFIED",
                           "container_candidate_count":sum(x["kind"]=="container" for x in links)})
        except OSError as exc: process_errors.append({"pid":p.name,**error_record(exc)})
    startup=[]
    home=Path.home()
    for directory in (Path("/etc/xdg/autostart"),home/".config/autostart",home/".config/systemd/user"):
        if not directory.is_dir() or directory.is_symlink(): continue
        for p in sorted(directory.iterdir()):
            startup.append({"path":str(p),"kind":"SYMLINK" if p.is_symlink() else "ENTRY",
                            "matching_unit_names":[{"unit":name,"scope":scope} for name,scope in units if p.name==name],
                            "status":"REVIEW_ONLY"})
    service_recheck=recheck_runtime_services(ai)
    recheck=recheck_runtime_containers(docker,ai)
    return {"services":services,"docker":docker,"process_candidates":ai,"process_errors":process_errors,
            "docker_runtime_recheck":recheck,"service_runtime_recheck":service_recheck,
            "startup_candidates":startup,"complete":False,
            "authorization":"BLOCKED","note":"Process names/cgroups and startup paths are candidates, not ownership proof; no command lines or environments collected."}

def service_details_report(choices):
    rows=[]
    for row in choices:
        rows.append({"scope":row["scope"],"unit":row["unit"],"class":row["class"],
                     "details":safe_call(sa.unit_details,row["unit"],row["scope"])})
    return {"targets":rows,"authorization":"BLOCKED","complete":False,
            "note":"Fixed service properties; process ownership and future restart remain unverified."}

def docker_review(config,kind,targets):
    inv=inventory.collect_docker(config)
    resources={(r["kind"],r["target"]):r for r in inv.get("resources",[])}
    rows=[]
    for target in targets:
        row=resources.get((kind,target))
        if not row: rows.append({"target":target,"status":"UNVERIFIED"}); continue
        rows.append({"inventory":row,"recovery":safe_call(docker_recreate.inspect,kind,target)})
    return {"status":inv["status"],"daemon":inv["daemon"],"targets":rows,"authorization":"BLOCKED"}

def backup_choices():
    p=m.ROOT/"backups"
    if not p.is_dir() or p.is_symlink(): return []
    return [x for x in sorted(p.iterdir()) if x.is_dir() and not x.is_symlink()]

def manual_backup_review(p):
    """Check a conventional local SHA256SUMS list; never mint a manifest."""
    p=Path(p)
    manifest=p/"SHA256SUMS"
    if p.resolve()!=p.absolute() or manifest.is_symlink() or not manifest.is_file():
        return {"status":"NOT_AVAILABLE"}
    lines=manifest.read_text().splitlines()
    if not lines or len(lines)>1000: raise ValueError("empty or oversized checksum list")
    rows=[]; seen=set()
    for line in lines:
        match=re.fullmatch(r"([0-9a-fA-F]{64}) [ *](.+)",line)
        if not match: raise ValueError("unsupported checksum format")
        rel=Path(match.group(2))
        x=p/rel
        if rel.is_absolute() or ".." in rel.parts or x.resolve()!=x.absolute() or not x.is_file() or x in seen:
            raise ValueError("unsafe or duplicate checksum entry")
        seen.add(x)
        with x.open("rb") as stream: actual=hashlib.file_digest(stream,"sha256").hexdigest()
        rows.append({"file":str(rel),"matches":actual==match.group(1).lower()})
    return {"status":"CHECKSUMS_MATCH" if all(r["matches"] for r in rows) else "CHECKSUM_MISMATCH",
            "entries":rows,"recovery":"UNVERIFIED"}

def backup_review(path):
    from backup.data_backup import verify
    from backup.model_tree import verify as model_verify
    from core.engine import backup_digest
    p=Path(path).absolute()
    return {"path":str(p),"data":safe_call(verify,p),"model":safe_call(model_verify,p),
            "settings":safe_call(backup_digest,p),"manual":safe_call(manual_backup_review,p),
            "authorization":"BLOCKED","note":"Matching checksums or inspect/log backup do not establish complete recovery."}

def previous_targets(doc):
    """Only paths are reused; observations themselves are never used as fresh proof."""
    if doc.get("authorization")!="BLOCKED" or not isinstance(doc.get("targets"),list):
        raise ValueError("select a menu 09 namespace report")
    paths=[]
    for row in doc["targets"]:
        p=row.get("path")
        if not isinstance(p,str) or not Path(p).is_absolute(): raise ValueError("invalid target path")
        if p not in paths: paths.append(p)
    return paths

def mode_report(mode,data,previous=None):
    data=dict(data)
    data["review_mode"]=mode
    data["authorization"]="BLOCKED"
    data["execution_plan"]=False
    if mode=="ple-only" and previous is not None:
        data["target_observations"]=target_report(previous_targets(previous))
        data["evidence_reuse"]="PATHS_ONLY_FRESH_OBSERVATION"
    if mode=="keep-models":
        data["preservation"]={"host_model_paths":"KEEP","container_layers_and_images":"KEEP_PENDING_PROVENANCE",
            "volumes":"KEEP","networks":"NO_DELETE_AUTHORIZATION"}
    return data

def paths_overlap(a,b):
    a,b=Path(a),Path(b)
    return a==b or a in b.parents or b in a.parents

def host_dependencies(raw,resources,selected):
    """A mount reference is evidence of dependency, not necessarily active file use."""
    p=Path(raw)
    out=[]
    for c in resources:
        if c.get("kind")!="container": continue
        for mt in c.get("mounts",[]):
            source=mt.get("Source")
            if mt.get("Type")!="bind" or not source or not Path(source).is_absolute(): continue
            if paths_overlap(p,Path(source)):
                out.append({"container":c["target"],"source":source,"destination":mt.get("Destination"),
                            "protected":c.get("class")=="PROTECTED","running":c.get("running"),
                            "selected":("container",c["target"]) in selected})
    return out

def additive_policy(config,targets):
    """Explicit exact-ID additions only; never weaken default or existing policy."""
    values=list(config["protected_targets"])
    for target in targets:
        if not isinstance(target,str) or not target: raise ValueError("invalid target")
        if target not in values: values.append(target)
    return {"schema":1,"protected_targets":sorted(values)}

def intent_review(mode,rows,paths,disposition,config,live=None):
    if disposition not in ("recover","discard"): raise ValueError("invalid disposition")
    selected={(r.get("kind"),r.get("target")) for r in rows}
    live=live or {"resources":[],"status":"UNVERIFIED"}
    index={(r["kind"],r["target"]):r for r in live.get("resources",[])}
    blockers=[]
    for key in selected:
        current=index.get(key)
        if not current or live.get("status")!="OBSERVED": blockers.append({"target":list(key),"reason":"LIVE_INVENTORY_UNVERIFIED"}); continue
        original=next(r for r in rows if (r.get("kind"),r.get("target"))==key)
        if original.get("identity")!=current.get("identity") or not current.get("identity"):
            blockers.append({"target":list(key),"reason":"IDENTITY_DRIFT_OR_MISSING"})
        if current["class"]=="PROTECTED": blockers.append({"target":list(key),"reason":"PROTECTED","details":current.get("protection_reasons",[])})
        if key[0]=="container" and (current.get("running") is not False or current.get("restarting") is not False):
            blockers.append({"target":list(key),"reason":"CONTAINER_NOT_STOPPED"})
        if key[0]=="network" and current.get("attached"): blockers.append({"target":list(key),"reason":"NETWORK_ATTACHED"})
        if key[0] in ("image","volume","network"):
            for c in live.get("resources",[]):
                if c["kind"]!="container" or ("container",c["target"]) in selected: continue
                if (key[0]=="image" and c.get("image")==key[1] or
                    key[0]=="volume" and any(m.get("Type")=="volume" and m.get("Name")==key[1] for m in c.get("mounts",[])) or
                    key[0]=="network" and current.get("name") in c.get("networks",[])):
                    blockers.append({"target":list(key),"reason":"RETAINED_CONTAINER_DEPENDENCY","container":c["target"]})
    host_rows=[]
    for row in paths:
        tree=row.get("evidence",{})
        refs=host_dependencies(row["path"],live.get("resources",[]),selected)
        host_rows.append({**row,"docker_bind_references":refs})
        if not tree.get("identity") or tree.get("errors") or tree.get("truncated") or tree.get("boundaries") or tree.get("git_ancestors"):
            blockers.append({"path":row["path"],"reason":"HOST_BOUNDARY_OR_INCOMPLETE_EVIDENCE"})
        if live.get("status")!="OBSERVED": blockers.append({"path":row["path"],"reason":"DOCKER_INVENTORY_UNVERIFIED"})
        if any(r["protected"] or r["running"] is not False or not r["selected"] for r in refs):
            blockers.append({"path":row["path"],"reason":"RETAINED_OR_ACTIVE_MOUNT_REFERENCE"})
        if tree.get("outside_link_candidates"):
            blockers.append({"path":row["path"],"reason":"EXTERNAL_HARDLINK_REVIEW_REQUIRED"})
    # Explicit workflow contract, not a runnable plan. Keep existing recovery engine separate.
    phases=[]
    for kind in ("container","image","volume","network"):
        for row in rows:
            if row.get("kind")==kind:
                phases.append({"kind":kind,"target":row["target"],"identity":row.get("identity"),
                    "action":"REVIEW_ONLY","required":["live identity","protection/dependencies","operator approval"]})
    for row in host_rows:
        phases.append({"kind":row.get("kind","storage"),"target":row["path"],"action":"REVIEW_ONLY",
            "required":["Git/mount/link boundaries","fresh writer evidence","operator approval"]})
    contract={"kind":"RECOVERY_REQUIRED" if disposition=="recover" else "INTENTIONAL_DISCARD_NO_RECOVERY_CLAIM",
              "required_evidence":["settings/data/restore evidence per existing recovery gate"] if disposition=="recover" else
              ["verified metadata provenance","retained resource review","explicit irreversible-loss acknowledgement","separate exact target approval"],
              "execution_status":"BLOCKED","phases":phases}
    if not rows and not paths: blockers.append({"reason":"NO_TARGETS_SELECTED"})
    blockers.append({"reason":"WRITER_AND_EXECUTION_CONTRACT_NOT_ACCEPTED"})
    return {"review_schema":1,"kind":"CLEANUP_INTENT_REVIEW","mode":mode,
            "disposition":disposition,"docker_targets":rows,"host_targets":host_rows,"policy":config,
            "daemon":live.get("daemon"),"inventory_status":live.get("status"),"blockers":blockers,"contract":contract,
            "allocation":allocation_summary([x.get("evidence",{}) for x in paths]),
            "recovery":"UNVERIFIED","authorization":"BLOCKED","execution_plan":False,
            "note":"Intent only. Discard is not approval, does not relax protection, and cannot be passed as a wizard execution plan."}

def compare_intent(doc,config):
    if doc.get("kind")!="CLEANUP_INTENT_REVIEW" or doc.get("policy")!=config: raise ValueError("intent or policy mismatch")
    live=inventory.collect_docker(config)
    paths=[]
    for row in doc.get("host_targets",[]):
        fresh=safe_call(tree_evidence,row["path"])
        paths.append({**row,"evidence":fresh,"prior_metadata_match":bool(fresh.get("metadata_fingerprint") and fresh.get("metadata_fingerprint")==row.get("evidence",{}).get("metadata_fingerprint"))})
    result=intent_review(doc["mode"],doc["docker_targets"],paths,doc["disposition"],config,live)
    result["prior_digest"]=rp.digest(doc)
    result["daemon_match"]=bool(doc.get("daemon") and doc.get("daemon")==live.get("daemon"))
    if not result["daemon_match"]: result["blockers"].append({"reason":"DAEMON_DRIFT"})
    for row in paths:
        if not row["prior_metadata_match"]: result["blockers"].append({"path":row["path"],"reason":"HOST_METADATA_DRIFT_OR_MISSING"})
    return result

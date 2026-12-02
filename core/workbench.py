"""통합 검토 UI. 메뉴에서 임의 명령이나 실제 삭제를 실행하지 않는다."""
import json
from pathlib import Path
import sys
import subprocess
import os
import manager as m
import reset_plan as rp
from core import inventory,planner,engine,session,backup_gate
from core import wizard_evidence as ev
from core import field_evidence as field
from analyzers import system_analyzer as sa,settings_provenance,storage_discovery,conda_discovery
from acceptance import runner
from cleanup import cache_cleanup

MODES={
    "custom":("CONDITIONAL","Selected image only; backup and independent restore evidence required"),
    "docker-only":("PARTIAL","Image only; container, volume, network and build cache blocked"),
    "ple-only":("BLOCKED","Global mapping and writer evidence unavailable"),
    "keep-models":("BLOCKED","Model preservation provenance incomplete; network deletion blocked"),
    "full":("BLOCKED","Full Docker/host recovery and hardware acceptance incomplete")
}
MENU={
    "01":("System inventory","OBSERVE"),
    "02":("Preflight / postflight","OBSERVE"),
    "03":("System settings provenance","OBSERVE"),
    "04":("Docker container recovery review","OBSERVE"),
    "05":("Docker image cleanup plan","PLAN"),
    "06":("Docker volume drift review","PLAN"),
    "07":("Docker network recovery review","OBSERVE"),
    "08":("Docker build cache usage","OBSERVE"),
    "09":("PLE namespace review","OBSERVE"),
    "10":("AI model / storage discovery","OBSERVE"),
    "11":("AI cache inventory","OBSERVE"),
    "12":("Python / Conda environment review","OBSERVE"),
    "13":("AI service inventory","OBSERVE"),
    "14":("Custom cleanup plan","PLAN"),
    "15":("Docker-only plan","PLAN"),
    "16":("PLE-only review","BLOCKED"),
    "17":("Keep-models review","BLOCKED"),
    "18":("Full reset review","BLOCKED"),
    "B":("Backup verification","OBSERVE"),
    "R":("Restore planning","PLAN"),
    "Q":("Quarantine review","OBSERVE"),
    "S":("Session journal","OBSERVE"),
    "V":("System verification / plan gate review","OBSERVE"),
    "L":("Local reports list","OBSERVE"),
    "0":("Exit","")
}

def classify_docker(inv):
    rows=[]
    for x in inv.get("resources",[]):
        kind=x.get("kind")
        if x.get("class")=="PROTECTED": status,reason="PROTECTED","Protection policy (see protection_reasons)"
        elif inv.get("status")!="OBSERVED" or x.get("class")!="REVIEW_REQUIRED": status,reason="UNVERIFIED","Incomplete inventory"
        elif kind!="image": status,reason="BLOCKED","Complete recovery not accepted"
        elif any(c.get("kind")=="container" and c.get("image")==x.get("target") for c in inv["resources"]):
            status,reason="IN_USE","Referenced by a container (including stopped)"
        else: status,reason="BACKUP_REQUIRED","Plan, backup, independent load evidence and approval required"
        rows.append({**x,"cleanup_status":status,"reason":reason})
    return rows

def review(config):
    data=inventory.collect(config)
    docker=data.get("docker",{})
    return {"schema":1,"inventory":data,"docker_review":classify_docker(docker),
            "modes":{k:{"status":v[0],"reason":v[1]} for k,v in MODES.items()},
            "host_cleanup":{"ple":"LIMITED_SEPARATE_CLI","models":"SINGLE_FILE_ONLY","cache_purge":"LIMITED_SEPARATE_CLI",
                "venv_purge":"BLOCKED","conda":"BLOCKED","live_settings":"BLOCKED",
                "cache_venv_quarantine":"SEPARATE_REVIEWED_CLI","user_service":"SEPARATE_REVIEWED_CLI"},
            "overall":"NOT_CERTIFIED"}

def plan_review(plan,config,settings=None,data=None):
    planner.validate(plan,config)
    mode=plan["mode"]
    if mode not in ("custom","docker-only") or any(x["kind"]!="image" for x in plan["docker"]["items"]):
        return {"status":"BLOCKED","reason":"Only custom/docker-only image plans can be applied"}
    if settings is None or data is None:
        return {"status":"BACKUP_REQUIRED","reason":"Both settings and data backup required"}
    bh=engine.backup_digest(settings)
    dh=backup_gate.check(plan,data)
    return {"status":"GATES_OBSERVED","settings_digest":bh,"data_digest":dh,
            "reason":"Not an authorization; live revalidation and explicit approval required"}

def show(value):
    print(json.dumps(value,indent=2,ensure_ascii=False))

def ask(label):
    value=input(label+" (blank cancels): ").strip()
    if not value: raise ValueError("cancelled")
    return value

def ask_choice(label,choices):
    while True:
        value=ask(label+" ["+"/".join(choices)+"]").lower()
        if value in choices: return value
        print("Invalid choice; enter one of:",", ".join(choices))

def ask_path(label,existing=None):
    while True:
        value=ask(label)
        p=Path(value).expanduser().absolute()
        if existing=="directory" and (not p.is_dir() or p.is_symlink()):
            print("Existing regular directory required."); continue
        if existing=="file" and (not p.is_file() or p.is_symlink()):
            print("Existing regular file required."); continue
        return str(p)

def module(name,*args):
    # All module names and action flags are chosen by this program.
    if any(str(x).startswith("-") for x in args if str(x) not in ("--output",)):
        raise ValueError("option-like input not allowed")
    m.run([sys.executable,"-m",name,*map(str,args)])

def report(label,data):
    """Save full local evidence, display concise counts; detail is opt-in."""
    ev.save_report(label,data)
    show(ev.summarize(data))
    if input("Show full JSON? [y/N]: ").strip().lower()=="y": show(data)

def row_label(row):
    return str(row.get("kind",""))+" "+str(row.get("name") or ", ".join(row.get("tags",[])) or "")+" "+str(row.get("target",""))+" "+str(row.get("cleanup_status",row.get("class","")))

def pick_docker(config,kind=None):
    inv=inventory.collect_docker(config)
    rows=classify_docker(inv)
    return ev.choose([r for r in rows if kind is None or r["kind"]==kind],"Select resources",row_label)

def pick_roots():
    docker=sa.docker()
    choices=ev.root_choices(Path.home(),docker)
    rows=ev.choose(choices,"Select storage roots",lambda r:r["path"]+" "+r["presence"]+" "+", ".join(r["provenance"]))
    while True:
        extra=input("Additional absolute directory (blank done): ").strip()
        if not extra: break
        if not Path(extra).is_absolute(): print("Absolute path required"); continue
        if not any(r["path"]==extra for r in rows):
            rows.append({"path":extra,"presence":ev.presence(Path(extra)),"provenance":["explicit"]})
    return rows,docker

def pick_backup():
    rows=ev.choose(ev.backup_choices(),"Select backup directory",str,single=True)
    if rows:
        if len(rows)!=1: raise ValueError("select one backup")
        return str(rows[0])
    return ask_path("Backup directory (explicit path)","directory")

def pick_local_report(pattern="*.json",optional=False):
    choices=[p for p in sorted(ev.report_dir().glob(pattern)) if p.is_file() and not p.is_symlink()]
    rows=ev.choose(choices,"Select report",str,single=True)
    if not rows and optional: return None
    if not rows:
        return Path(ask_path("Existing JSON path","file"))
    if len(rows)!=1: raise ValueError("select one report")
    return rows[0]

def read_report(path):
    data,identity=ev.load_report(path)
    print("Report SHA256:",identity["file_sha256"],"integrity:",identity["integrity"])
    return data

def image_plan(config,mode):
    inv=inventory.collect_docker(config)
    rows=classify_docker(inv)
    choices=[x for x in rows if x["cleanup_status"]=="BACKUP_REQUIRED"]
    if not choices: print("No eligible image candidates"); return
    selected=ev.choose(choices,"Select image numbers",row_label)
    if not selected: return
    plan=planner.build(mode,[("image",r["target"]) for r in selected],config)
    print("Plan mode:",mode,"selected images:",len(selected),"Identity:",rp.digest(plan))
    while True:
        path=input("New plan path (blank automatic): ").strip()
        if not path: ev.save_report("image-plan",plan); break
        try:
            rp.save(path,plan); print("Saved plan:",path,"Identity:",rp.digest(plan)); break
        except OSError as exc: print("Cannot save plan; choose a new path:",exc)

def dispatch(choice,config):
    if choice=="01": report("01-inventory",review(config))
    elif choice=="02":
        action=ask_choice("Baseline action",("capture","compare"))
        if action=="capture": report("02-baseline",runner.capture())
        elif action=="compare": report("02-comparison",runner.compare(read_report(pick_local_report()),read_report(pick_local_report())))
        else: raise ValueError("invalid action")
    elif choice=="03": report("03-settings",settings_provenance.inspect())
    elif choice in ("04","07"):
        kind="container" if choice=="04" else "network"
        rows=pick_docker(config,kind)
        if rows: report(choice+"-"+kind,ev.docker_review(config,kind,[r["target"] for r in rows]))
    elif choice=="05": image_plan(config,"docker-only")
    elif choice=="06":
        p=pick_backup()
        report("06-backup-review",ev.backup_review(p))
        name=input("Independent volume trial report filename (blank skips drift review): ").strip()
        if name:
            from backup.volume_drift import compare
            report("06-volume-drift",ev.capture_review(compare,p,name))
    elif choice=="08":
        report("08-build-cache",sa.command(m.DOCKER+["system","df","-v"]))
        print("Build cache deletion BLOCKED")
    elif choice=="09":
        print("Effective UID:",os.geteuid(),"; permission/race errors do not establish global quiescence.")
        if os.geteuid()!=0: print("Ordinary-user coverage may be partial; no automatic elevation.")
        action=ask_choice("Choose discovered files or explicit paths",("report","path"))
        if action=="report":
            data=read_report(pick_local_report("10-storage-*.json"))
            choices=[]
            for root in data.get("roots",[]):
                for row in root.get("discovery",{}).get("candidates",[]):
                    if row.get("kind")=="FILE_CANDIDATE": choices.append(row)
            rows=ev.choose(choices,"Select files",lambda r:r["path"]+" "+str(r.get("bytes",0))+" bytes")
            paths=[r["path"] for r in rows]
        elif action=="path":
            paths=[ask_path("Absolute file path","file")]
            while True:
                extra=input("Additional absolute file (blank done): ").strip()
                if not extra: break
                if not Path(extra).is_absolute(): print("Absolute path required"); continue
                if extra not in paths: paths.append(extra)
        else: raise ValueError("invalid action")
        if any(not Path(p).is_absolute() for p in paths): raise ValueError("absolute path required")
        if paths:
            data=ev.target_report(paths)
            report("09-namespace",data)
            if os.geteuid()!=0:
                print("Optional sudo observation only. This runs the checked-out Wizard code as root; verify/trust the checkout first.")
                if input("Run privileged read-only target observation? Type OBSERVE to consent: ").strip()=="OBSERVE":
                    privileged=ev.safe_call(ev.elevated_target_report,paths)
                    report("09-namespace-privileged",privileged)
    elif choice=="10":
        rows,docker=pick_roots()
        paths=[r["path"] for r in rows if r["presence"]=="PRESENT"]
        data=ev.storage_report(paths,docker)
        data["selected_roots"]=rows
        report("10-storage",data)
    elif choice=="11":
        rows=cache_cleanup.candidates()
        trees=[ev.safe_call(ev.tree_evidence,r["path"]) for r in rows if r["status"] in ("REVIEW_REQUIRED","OBSERVE_ONLY")]
        report("11-cache",{"candidates":rows,"tree":trees,"allocation":ev.allocation_summary(trees),"authorization":"BLOCKED"})
    elif choice=="12":
        report("12-environments",{"conda":ev.safe_call(conda_discovery.discover),"python":ev.venv_report(Path.home()),"authorization":"BLOCKED"})
    elif choice=="13":
        data=ev.runtime_report(config)
        report("13-services",data)
        choices=[{**r,"scope":scope} for scope,group in data["services"].items()
                 for r in group.get("units",{}).get("candidates",[]) if r.get("class")!="UNKNOWN"]
        rows=ev.choose(choices,"Select services for PID/startup detail",lambda r:r["scope"]+" "+r["unit"]+" "+r["class"])
        if rows: report("13-service-details",ev.service_details_report(rows))
    elif choice in ("14","15"):
        mode="custom" if choice=="14" else "docker-only"
        action=ask_choice("Intent review, existing image plan, protection policy or evidence",("intent","image","policy","evidence"))
        if action=="evidence":
            intent,source=ev.load_report(pick_local_report(choice+"-intent-*.json"))
            if intent.get("mode")!=mode or intent.get("policy")!=config: raise ValueError("intent mode or policy changed")
            candidates=field.candidates(intent)
            rows=[]
            if candidates:
                while True:
                    query=input("Filter file paths (blank shows largest 50): ").strip()
                    page,total=field.candidate_page(candidates,query)
                    print("Showing",len(page),"of",total,"matching files;",len(candidates),"total. Refine filter for other targets.")
                    if not page:
                        if input("Try another filter? [y/N]: ").strip().lower()=="y": continue
                        break
                    rows=ev.choose(page,"Select exact files for fresh writer evidence",lambda r:r["path"]+" "+str(r["bytes"])+" bytes")
                    if rows or input("Try another filter? [y/N]: ").strip().lower()!="y": break
            privileged=False
            if rows and os.geteuid()!=0:
                privileged=input("Trusted checkout: run privileged read-only observation? Type OBSERVE: ").strip()=="OBSERVE"
            report(choice+"-evidence",field.collect(intent,config,[r["path"] for r in rows],privileged,source,mode))
        elif action=="policy":
            rows=pick_docker(config)
            if rows:
                updated=ev.additive_policy(config,[r["target"] for r in rows])
                print("Add exact-ID protection only; default rules remain in force.")
                if input("Save and use this additional protection in current Wizard? Type PROTECT: ").strip()=="PROTECT":
                    path=ev.save_report("protection-policy",updated)
                    config.update(updated)
                    print("Policy active for current session; reuse with --config",path)
        elif action=="image": image_plan(config,mode)
        elif action=="intent":
            rows=pick_docker(config)
            paths=[]
            if mode=="custom":
                selected,_=pick_roots()
                paths=[{"path":r["path"],"kind":"storage","evidence":ev.safe_call(ev.tree_evidence,r["path"])} for r in selected if r["presence"]=="PRESENT"]
                caches=ev.choose(cache_cleanup.candidates(),"Select cache roots for intent review",lambda r:r["path"]+" "+r["status"])
                paths.extend({"path":r["path"],"kind":"cache","classification":r["status"],
                    "evidence":ev.safe_call(ev.tree_evidence,r["path"])} for r in caches)
            disposition=ask_choice("Recovery or intentional discard (review only)",("recover","discard"))
            report(choice+"-intent",ev.intent_review(mode,rows,paths,disposition,config,inventory.collect_docker(config)))
        else: raise ValueError("invalid action")
    elif choice in ("16","17","18"):
        mode={"16":"ple-only","17":"keep-models","18":"full"}[choice]
        print(mode,*MODES[mode])
        previous=None
        if mode=="ple-only":
            p=pick_local_report("09-namespace-*.json",optional=True)
            if p: previous=read_report(p)
        data=ev.mode_report(mode,review(config),previous)
        if mode=="ple-only" and previous is not None and os.geteuid()!=0:
            if input("Fresh privileged target review (trusted checkout only)? Type OBSERVE to consent: ").strip()=="OBSERVE":
                data["privileged_target_observations"]=ev.safe_call(ev.elevated_target_report,ev.previous_targets(previous))
        report(choice+"-mode",data)
    elif choice=="B":
        report("B-backup",ev.backup_review(pick_backup()))
    elif choice=="R":
        from backup import data_backup,model_tree
        from cleanup import host_cleanup
        kind=ask_choice("Restore review",("file","model","quarantine"))
        if kind=="file": data=ev.capture_review(data_backup.restore_host,pick_backup(),ask_path("New file path"))
        elif kind=="model": data=ev.capture_review(model_tree.restore,pick_backup(),ask_path("New directory"))
        else: data=ev.capture_review(host_cleanup.restore,ask_path("Quarantine directory","directory"))
        report("R-restore",data)
    elif choice=="Q":
        from cleanup import space_reclamation as space
        kind=ask_choice("Quarantine review",("file","cache"))
        if kind=="file": data=ev.safe_call(space.file_review,ask_path("Quarantined file","file"),pick_backup())
        else: data=ev.safe_call(space.cache_review,ask_path("Quarantined cache","directory"))
        report("Q-quarantine",data)
    elif choice=="S":
        root=m.ROOT/"sessions"
        choices=[p for p in sorted(root.iterdir()) if p.is_dir() and not p.is_symlink()] if root.is_dir() and not root.is_symlink() else []
        rows=ev.choose(choices,"Select session",str,single=True)
        path=rows[0] if len(rows)==1 else Path(ask_path("Session directory","directory"))
        report("S-journal",ev.safe_call(session.history,path))
    elif choice=="V":
        action=ask_choice("Verification",("system","plan","compare"))
        if action=="system": report("V-system",sa.command(["bash",str(m.ROOT/"verify.sh")]))
        elif action=="compare":
            a,first=ev.load_report(pick_local_report())
            b,second=ev.load_report(pick_local_report())
            report("V-plan-comparison",{"same_document":a==b,"first_file":first,"second_file":second,"first_digest":rp.digest(a),"second_digest":rp.digest(b),
                "first_items":a.get("docker",{}).get("items"),"second_items":b.get("docker",{}).get("items"),"authorization":"BLOCKED"})
        else:
            plan,source=ev.load_report(pick_local_report())
            if plan.get("kind")=="CLEANUP_INTENT_REVIEW":
                result=ev.safe_call(ev.compare_intent,plan,config)
                result["source_report"]=source
                report("V-intent",result)
            else:
                settings=input("Select settings backup? [y/N]: ").strip().lower()=="y"
                data=input("Select data backup? [y/N]: ").strip().lower()=="y"
                settings_path=pick_backup() if settings else None
                data_path=pick_backup() if data else None
                result=ev.safe_call(plan_review,plan,config,settings_path,data_path)
                result["plan_digest"]=rp.digest(plan)
                result["source_report"]=source
                result["authorization"]="BLOCKED"
                result["settings_review"]=ev.safe_call(engine.backup_digest,settings_path) if settings_path else "NOT_RUN"
                result["data_review"]=ev.safe_call(backup_gate.check,plan,data_path) if data_path else "NOT_RUN"
                report("V-plan-gate",result)
    elif choice=="L":
        rows={}
        for name in ("reports","backups","sessions","logs"):
            p=m.ROOT/name
            rows[name]=[]
            if p.is_dir() and not p.is_symlink():
                for child in sorted(p.iterdir()):
                    if child.is_symlink(): continue
                    rows[name].append({"name":child.name,"type":"directory" if child.is_dir() else "file"})
            print(name+":",len(rows[name]))
            for row in rows[name]: print(" ",row["name"])
        report("L-local-list",rows)
    else: raise ValueError("unknown menu selection")

def menu(config):
    while True:
        print("\n=== DGX Spark Clean Reset v0.9.6 | REVIEW ONLY ===")
        for k,(label,status) in MENU.items(): print(f"[{k}] {label} {status}")
        try:
            choice=input("> ").strip().upper()
            if choice=="0": return
            if choice.isdecimal(): choice=choice.zfill(2)
            if choice not in MENU: print("Invalid menu number; select a listed item."); continue
            dispatch(choice,config)
        except (EOFError,KeyboardInterrupt): return
        except subprocess.CalledProcessError as exc:
            print("Command failed; see diagnostic above (exit",exc.returncode,")")
        except Exception as exc: print("BLOCKED:",exc)

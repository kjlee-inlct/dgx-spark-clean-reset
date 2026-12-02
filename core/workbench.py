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
        if x.get("class")=="PROTECTED": status,reason="PROTECTED","Protection policy"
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

def module(name,*args):
    # All module names and action flags are chosen by this program.
    if any(str(x).startswith("-") for x in args if str(x) not in ("--output",)):
        raise ValueError("option-like input not allowed")
    m.run([sys.executable,"-m",name,*map(str,args)])

def report(label,data):
    """Save full local evidence, display concise counts; detail is opt-in."""
    ev.save_report(label,data)
    if isinstance(data,dict):
        summary={k:(len(v) if isinstance(v,(list,dict)) else v) for k,v in data.items()}
        show(summary)
    else: print("Rows:",len(data))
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
    extra=input("Additional absolute directory (blank none): ").strip()
    if extra:
        if not Path(extra).is_absolute(): raise ValueError("absolute path required")
        rows.append({"path":extra,"presence":ev.presence(Path(extra)),"provenance":["explicit"]})
    return rows,docker

def pick_backup():
    rows=ev.choose(ev.backup_choices(),"Select backup directory",str)
    if rows:
        if len(rows)!=1: raise ValueError("select one backup")
        return str(rows[0])
    return ask("Backup directory (explicit path)")

def pick_local_report(pattern="*.json",optional=False):
    choices=[p for p in sorted(ev.report_dir().glob(pattern)) if p.is_file() and not p.is_symlink()]
    rows=ev.choose(choices,"Select report",str)
    if not rows and optional: return None
    if not rows:
        p=Path(ask("Existing JSON path"))
        if not p.is_file() or p.is_symlink(): raise ValueError("regular report required")
        return p
    if len(rows)!=1: raise ValueError("select one report")
    return rows[0]

def image_plan(config,mode):
    inv=inventory.collect_docker(config)
    rows=classify_docker(inv)
    choices=[x for x in rows if x["cleanup_status"]=="BACKUP_REQUIRED"]
    if not choices: print("No eligible image candidates"); return
    for i,x in enumerate(choices,1): print(i,row_label(x))
    nums=ev.selections(ask("Select image numbers (space or comma separated)"),len(choices))
    plan=planner.build(mode,[("image",choices[n]["target"]) for n in nums],config)
    show(plan)
    path=input("New plan path (blank automatic): ").strip()
    if path: rp.save(path,plan); print("Saved plan:",path,"Identity:",rp.digest(plan))
    else: ev.save_report("image-plan",plan)

def dispatch(choice,config):
    if choice=="01": report("01-inventory",review(config))
    elif choice=="02":
        action=ask("capture or compare")
        if action=="capture": report("02-baseline",runner.capture())
        elif action=="compare": report("02-comparison",runner.compare(rp.load(pick_local_report()),rp.load(pick_local_report())))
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
        if name: module("backup.volume_drift",p,name)
    elif choice=="08":
        report("08-build-cache",sa.command(m.DOCKER+["system","df","-v"]))
        print("Build cache deletion BLOCKED")
    elif choice=="09":
        print("Effective UID:",os.geteuid(),"; permission/race errors do not establish global quiescence.")
        if os.geteuid()!=0: print("Ordinary-user coverage may be partial; no automatic elevation.")
        action=ask("report (select discovered files) or path (explicit)")
        if action=="report":
            data=rp.load(pick_local_report("10-storage-*.json"))
            choices=[]
            for root in data.get("roots",[]):
                for row in root.get("discovery",{}).get("candidates",[]):
                    if row.get("kind")=="FILE_CANDIDATE": choices.append(row)
            rows=ev.choose(choices,"Select files",lambda r:r["path"]+" "+str(r.get("bytes",0))+" bytes")
            paths=[r["path"] for r in rows]
        elif action=="path":
            paths=[ask("Absolute file path")]
            while True:
                extra=input("Additional absolute file (blank done): ").strip()
                if not extra: break
                if not Path(extra).is_absolute(): print("Absolute path required"); continue
                if extra not in paths: paths.append(extra)
        else: raise ValueError("invalid action")
        if any(not Path(p).is_absolute() for p in paths): raise ValueError("absolute path required")
        if paths: report("09-namespace",ev.target_report(paths))
    elif choice=="10":
        rows,docker=pick_roots()
        paths=[r["path"] for r in rows if r["presence"]=="PRESENT"]
        data=ev.storage_report(paths,docker)
        data["selected_roots"]=rows
        report("10-storage",data)
    elif choice=="11":
        rows=cache_cleanup.candidates()
        report("11-cache",{"candidates":rows,"tree":[ev.safe_call(ev.tree_evidence,r["path"]) for r in rows if r["status"] in ("REVIEW_REQUIRED","OBSERVE_ONLY")],"authorization":"BLOCKED"})
    elif choice=="12":
        report("12-environments",{"conda":ev.safe_call(conda_discovery.discover),"python":ev.venv_report(Path.home()),"authorization":"BLOCKED"})
    elif choice=="13": report("13-services",ev.runtime_report(config))
    elif choice in ("14","15"):
        mode="custom" if choice=="14" else "docker-only"
        action=ask("intent (all resource review) or image (existing executable plan format)")
        if action=="image": image_plan(config,mode)
        elif action=="intent":
            rows=pick_docker(config)
            paths=[]
            if mode=="custom":
                selected,_=pick_roots()
                paths=[{"path":r["path"],"kind":"storage","evidence":ev.safe_call(ev.tree_evidence,r["path"])} for r in selected if r["presence"]=="PRESENT"]
                caches=ev.choose(cache_cleanup.candidates(),"Select cache roots for intent review",lambda r:r["path"]+" "+r["status"])
                paths.extend({"path":r["path"],"kind":"cache","classification":r["status"],
                    "evidence":ev.safe_call(ev.tree_evidence,r["path"])} for r in caches)
            disposition=ask("recover or discard (intent only)")
            report(choice+"-intent",ev.intent_review(mode,rows,paths,disposition,config))
        else: raise ValueError("invalid action")
    elif choice in ("16","17","18"):
        mode={"16":"ple-only","17":"keep-models","18":"full"}[choice]
        print(mode,*MODES[mode])
        previous=None
        if mode=="ple-only":
            p=pick_local_report("09-namespace-*.json",optional=True)
            if p: previous=rp.load(p)
        report(choice+"-mode",ev.mode_report(mode,review(config),previous))
    elif choice=="B":
        kind=ask("data, model or settings")
        path=pick_backup()
        if kind=="data": module("backup.data_backup","verify",path)
        elif kind=="model": module("backup.model_tree","verify",path)
        elif kind=="settings": print("Settings SHA256:",engine.backup_digest(path))
        else: raise ValueError("invalid backup type")
    elif choice=="R":
        kind=ask("file, model or quarantine")
        if kind=="file": module("backup.data_backup","restore-host",ask("Backup directory"),ask("New file path"))
        elif kind=="model": module("backup.model_tree","restore",ask("Backup directory"),ask("New directory"))
        elif kind=="quarantine": module("cleanup.host_cleanup","restore",ask("Quarantine directory"))
        else: raise ValueError("invalid restore type")
    elif choice=="Q":
        kind=ask("file or cache")
        if kind=="file": module("cleanup.space_reclamation","file",ask("Quarantined file"),ask("Backup directory"))
        elif kind=="cache": module("cleanup.space_reclamation","cache",ask("Quarantined cache"))
        else: raise ValueError("invalid quarantine type")
    elif choice=="S": show(session.history(Path(ask("Session directory"))))
    elif choice=="V":
        action=ask("system or plan")
        if action=="system": m.run(["bash",str(m.ROOT/"verify.sh")])
        elif action=="plan":
            plan=rp.load(pick_local_report())
            if plan.get("kind")=="CLEANUP_INTENT_REVIEW": show({"status":"BLOCKED","reason":"Intent review is not executable"})
            else:
                show(plan_review(plan,config,input("Settings backup (blank none): ").strip() or None,input("Data backup (blank none): ").strip() or None))
        else: raise ValueError("invalid verification action")
    elif choice=="L":
        for name in ("reports","backups","sessions","logs"):
            p=m.ROOT/name
            print(name+":")
            if p.is_dir() and not p.is_symlink():
                for child in sorted(p.iterdir()): print(" ",child.name)
    else: raise ValueError("unknown menu selection")

def menu(config):
    while True:
        print("\n=== DGX Spark Clean Reset v0.9.6 | REVIEW ONLY ===")
        for k,(label,status) in MENU.items(): print(f"[{k}] {label} {status}")
        try:
            choice=input("> ").strip().upper()
            if choice=="0": return
            if choice.isdecimal(): choice=choice.zfill(2)
            dispatch(choice,config)
        except (EOFError,KeyboardInterrupt): return
        except subprocess.CalledProcessError as exc:
            print("Command failed; see diagnostic above (exit",exc.returncode,")")
        except Exception as exc: print("BLOCKED:",exc)

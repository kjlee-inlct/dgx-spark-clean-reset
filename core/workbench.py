"""통합 검토 UI. 메뉴에서 임의 명령이나 실제 삭제를 실행하지 않는다."""
import json
from pathlib import Path
import sys
import manager as m
import reset_plan as rp
from core import inventory,planner,engine,session,backup_gate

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

def image_plan(config,mode):
    inv=inventory.collect_docker(config)
    rows=classify_docker(inv)
    choices=[x for x in rows if x["cleanup_status"]=="BACKUP_REQUIRED"]
    show(rows)
    if not choices: print("No eligible image candidates"); return
    for i,x in enumerate(choices,1): print(i,x["target"])
    nums=[int(x) for x in ask("Select image numbers (space or comma separated)").replace(","," ").split()]
    if not nums or len(set(nums))!=len(nums) or any(n<1 or n>len(choices) for n in nums): raise ValueError("invalid selection")
    plan=planner.build(mode,[("image",choices[n-1]["target"]) for n in nums],config)
    show(plan); rp.save(ask("New plan path"),plan)

def dispatch(choice,config):
    if choice=="01": show(review(config))
    elif choice=="02":
        action=ask("capture or compare")
        if action=="capture": module("acceptance.runner","capture",ask("New report path"))
        elif action=="compare": module("acceptance.runner","compare",ask("Before JSON"),ask("After JSON"),ask("New report path"))
        else: raise ValueError("invalid action")
    elif choice=="03": module("analyzers.settings_provenance")
    elif choice=="04": module("recovery.docker_recreate","container",ask("Full container ID"))
    elif choice in ("05","14","15"): image_plan(config,"custom" if choice=="14" else "docker-only")
    elif choice=="06": module("backup.volume_drift",ask("Backup directory"),ask("Trial report filename"))
    elif choice=="07": module("recovery.docker_recreate","network",ask("Full network ID"))
    elif choice=="08": m.run(m.DOCKER+["system","df","-v"]); print("Build cache deletion BLOCKED")
    elif choice=="09":
        print("Visible namespace only; permission/race errors do not establish global quiescence.")
        module("analyzers.namespace_analyzer",ask("Absolute file path"))
    elif choice=="10":
        print("Default roots only. For additional known roots: python3 -m analyzers.storage_discovery --root ABSOLUTE_PATH")
        module("analyzers.storage_discovery")
    elif choice=="11": module("cleanup.cache_cleanup")
    elif choice=="12":
        print("Conda deletion BLOCKED; Python/venv not assessed. See python3 -m cleanup.host_cleanup --help")
        module("analyzers.conda_discovery")
    elif choice=="13": m.run([sys.executable,str(m.ROOT/"analyze.py"),"services"])
    elif choice in ("16","17","18"):
        mode={"16":"ple-only","17":"keep-models","18":"full"}[choice]
        print(mode,*MODES[mode])
        print("Review only. Limited host CLI help: python3 -m cleanup.file_reclaim --help; python3 -m cleanup.cache_purge --help")
        show(review(config))
    elif choice=="B":
        kind=ask("data, model or settings")
        path=ask("Backup directory")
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
        elif action=="plan": show(plan_review(rp.load(ask("Plan JSON")),config,ask("Settings backup"),ask("Data backup")))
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
            dispatch(choice,config)
        except (EOFError,KeyboardInterrupt): return
        except Exception as exc: print("BLOCKED:",exc)

#!/usr/bin/env python3
"""명시적 Docker 정리 계획 및 초기화 전후 스냅샷. 호스트 파일 자동 삭제 금지."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import manager as m

KINDS=("container","network","image","volume")
LISTS={"container":["ps","-aq","--no-trunc"],"network":["network","ls","-q","--no-trunc"],
       "image":["image","ls","-aq","--no-trunc"],"volume":["volume","ls","-q"]}

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def inspect(kind,target):
    m.docker_command(kind,target)
    data=json.loads(m.run(m.DOCKER+[kind,"inspect",target],True).stdout)
    if len(data)!=1: raise ValueError("ambiguous target")
    d=data[0]
    if kind=="network" and (d.get("Name") in ("bridge","host","none") or d.get("Containers")):
        raise ValueError("protected or attached network")
    if kind=="container" and (d.get("State",{}).get("Running") or d.get("State",{}).get("Restarting")):
        raise ValueError("stop container first")
    # Only stable identity and configuration; dynamic timestamps are excluded.
    return {"kind":kind,"target":target,"identity":digest({k:d.get(k) for k in
        ("Id","Name","Created","CreatedAt","Config","HostConfig","Labels","Options","Driver","Mounts","RepoTags")})}

def daemon_identity():
    return m.run(m.DOCKER+["info","--format","{{.ID}}"],True).stdout.strip()

def make_plan(targets,keep_models=False):
    if not targets: raise ValueError("no explicit targets")
    if len(set(targets))!=len(targets): raise ValueError("duplicate targets")
    if keep_models and any(k=="volume" for k,t in targets):
        raise ValueError("keep-models protects all volumes")
    items=[inspect(k,t) for k,t in sorted(targets,key=lambda x:KINDS.index(x[0]))]
    daemon=daemon_identity()
    if not daemon: raise ValueError("unknown Docker daemon")
    return {"schema":1,"daemon":daemon,"keep_models":keep_models,"items":items}

def save(path,data):
    # Exclusive creation prevents overwriting a reviewed plan or report.
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w") as f: json.dump(data,f,indent=2,sort_keys=True); f.write("\n")

def load(path):
    return json.loads(Path(path).read_text())

def validate(plan):
    if set(plan)!={"schema","daemon","keep_models","items"} or plan["schema"]!=1:
        raise ValueError("unsupported plan")
    if type(plan["keep_models"]) is not bool: raise ValueError("invalid policy")
    targets=[(x["kind"],x["target"]) for x in plan["items"]]
    if make_plan(targets,plan["keep_models"])!=plan:
        raise ValueError("plan drift; regenerate")

def execute(plan,apply=False):
    validate(plan)
    print(json.dumps(plan,indent=2))
    if not apply: return
    if not m.approve("Docker batch "+digest(plan)+"; backups and system dependencies reviewed"):
        raise ValueError("cancelled")
    validate(plan)
    # Stop on first error; earlier completed deletions cannot be rolled back.
    for item in plan["items"]:
        kind,target=item["kind"],item["target"]
        if daemon_identity()!=plan["daemon"] or inspect(kind,target)!=item:
            raise ValueError("target drift")
        m.log("batch_intent",item=item)
        try: m.run(m.docker_command(kind,target))
        except Exception:
            m.log("batch_failed",item=item); raise
        m.log("batch_done",item=item)

def snapshot():
    data={"docker":{},"disk_free_bytes":shutil.disk_usage(Path.home()).free}
    for kind,cmd in LISTS.items():
        try: data["docker"][kind]=sorted(set(m.run(m.DOCKER+cmd,True).stdout.split()))
        except Exception as exc: data["docker"][kind]={"unverified":str(exc)}
    try:
        data["meminfo"]={line.split(":")[0]:int(line.split()[1])*1024
            for line in Path("/proc/meminfo").read_text().splitlines()
            if line.split(":")[0] in ("MemTotal","MemAvailable","Cached","SwapFree")}
    except (OSError,ValueError): data["meminfo"]={}
    return data

def compare(before,after):
    result={"disk_free_delta_bytes":after["disk_free_bytes"]-before["disk_free_bytes"],"docker":{}}
    for kind in KINDS:
        a,b=before["docker"][kind],after["docker"][kind]
        result["docker"][kind]={"removed":sorted(set(a)-set(b)),"added":sorted(set(b)-set(a))} if isinstance(a,list) and isinstance(b,list) else "UNVERIFIED"
    result["mem_delta_bytes"]={k:v-before["meminfo"][k] for k,v in after["meminfo"].items() if k in before["meminfo"]}
    return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    a=sub.add_parser("create"); a.add_argument("output"); a.add_argument("--target",nargs=2,action="append",required=True,metavar=("KIND","ID")); a.add_argument("--keep-models",action="store_true")
    a=sub.add_parser("execute"); a.add_argument("plan"); a.add_argument("--apply",action="store_true")
    a=sub.add_parser("snapshot"); a.add_argument("output")
    a=sub.add_parser("compare"); a.add_argument("before"); a.add_argument("after")
    a=p.parse_args()
    try:
        if a.action=="create": save(a.output,make_plan([tuple(x) for x in a.target],a.keep_models))
        elif a.action=="execute": execute(load(a.plan),a.apply)
        elif a.action=="snapshot": save(a.output,snapshot())
        elif a.action=="compare": print(json.dumps(compare(load(a.before),load(a.after)),indent=2))
        return 0
    except Exception as exc:
        print("BLOCKED:",exc,file=sys.stderr); return 2

if __name__=="__main__": sys.exit(main())

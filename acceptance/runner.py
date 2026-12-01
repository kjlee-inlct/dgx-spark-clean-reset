"""읽기 전용 baseline 및 postflight, 보수적 결과 판정."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import platform
import manager as m
import reset_plan as rp
from core import inventory
from core.policy import load_config
from analyzers import system_analyzer as sa

def observed(fn):
    try: return {"status":"OBSERVED","value":fn()}
    except Exception as exc: return {"status":"UNVERIFIED","error":str(exc)}

def read(path):
    return Path(path).read_text().strip().replace("\x00"," ")

def packages():
    text=m.run(["dpkg-query","-W","-f=${binary:Package}\t${Version}\t${db:Status-Status}\n"],True).stdout
    return {p[0]:p[1] for line in text.splitlines() if len(p:=line.split("\t"))==3 and p[2]=="installed"
            and re.search(r"nvidia|dgx|cuda|containerd|docker|linux-image",p[0],re.I)}

def capture():
    checks={
        "architecture":observed(platform.machine),
        "device_model":observed(lambda:read("/proc/device-tree/model")),
        "os":observed(lambda:read("/etc/os-release")),
        "kernel":observed(platform.release),
        "boot_id":observed(lambda:read("/proc/sys/kernel/random/boot_id")),
        "machine_id_hash":observed(lambda:hashlib.sha256(read("/etc/machine-id").encode()).hexdigest()),
        "gpu":sa.command(["nvidia-smi","--query-gpu=name,uuid,driver_version","--format=csv,noheader"]),
        "cuda":sa.command(["nvcc","--version"]),
        "docker_version":sa.command(m.DOCKER+["version","--format","{{.Server.Version}}"]),
        "ssh_service":sa.command(["systemctl","is-active","ssh"]),
        "routes":sa.command(["ip","-j","route"]),
        "packages":observed(packages),
        "inventory":observed(lambda:inventory.collect(load_config())),
        "snapshot":observed(rp.snapshot),
    }
    return {"schema":1,"captured_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "source_revision":sa.command(["git","-C",str(m.ROOT),"rev-parse","HEAD"]),
            "checks":checks,"manual":{"dashboard":"NOT_RUN","remote_ssh":"NOT_RUN","gpu_container":"NOT_RUN",
            "image_restore":"NOT_RUN","volume_restore":"NOT_RUN","ple_unused":"UNVERIFIED"},
            "overall":"NOT_CERTIFIED"}

def value(doc,key):
    row=doc["checks"].get(key,{})
    return row.get("value") if row.get("status")=="OBSERVED" else None

def compare(before,after):
    if before.get("schema")!=1 or after.get("schema")!=1: raise ValueError("unsupported baseline")
    identity=value(before,"machine_id_hash")
    if not identity or identity!=value(after,"machine_id_hash"): raise ValueError("host identity mismatch or unavailable")
    result={}
    for key in ("architecture","device_model","os","kernel","gpu","cuda","docker_version","ssh_service","routes","packages"):
        a,b=value(before,key),value(after,key)
        result[key]="UNVERIFIED" if a is None or b is None else ("UNCHANGED" if a==b else "CHANGED")
    a,b=value(before,"boot_id"),value(after,"boot_id")
    reboot="UNVERIFIED" if not a or not b else ("OBSERVED" if a!=b else "NOT_OBSERVED")
    x,y=value(before,"snapshot"),value(after,"snapshot")
    return {"comparison":result,"reboot":reboot,"resource_delta":rp.compare(x,y) if x and y else "UNVERIFIED",
            "overall":"NOT_CERTIFIED","note":"Unchanged does not establish healthy operation or factory provenance."}

def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest="action",required=True)
    a=sub.add_parser("capture"); a.add_argument("output")
    a=sub.add_parser("compare"); a.add_argument("before"); a.add_argument("after"); a.add_argument("output")
    a=p.parse_args()
    try:
        data=capture() if a.action=="capture" else compare(rp.load(a.before),rp.load(a.after))
        rp.save(a.output,data)
        print("Report:",a.output,"overall:",data["overall"])
        return 0
    except Exception as exc: print("BLOCKED:",exc,file=sys.stderr); return 2

if __name__=="__main__": sys.exit(main())

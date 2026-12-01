"""Bind mount 데이터의 명시적 백업 후보 조사. 호스트 경로 임의 복사 금지."""
import argparse
import json
from pathlib import Path
import sys
import manager as m
import reset_plan as rp

def collect(target):
    m.docker_command("container",target)
    rows=json.loads(m.run(m.DOCKER+["container","inspect",target],True).stdout)
    if len(rows)!=1 or rows[0].get("Id")!=target: raise ValueError("identity mismatch")
    result=[]
    for mount in rows[0].get("Mounts",[]):
        if mount.get("Type")!="bind": continue
        raw=mount.get("Source",""); p=Path(raw)
        result.append({"source":raw,"destination":mount.get("Destination"),"rw":mount.get("RW"),
                       "canonical_home_candidate":bool(p.is_absolute() and p.resolve()==p and Path.home().resolve() in p.parents),
                       "status":"REVIEW_REQUIRED","authorization":"BLOCKED"})
    return {"container":target,"mounts":result,"note":"Bind data is not included in rootfs export; use explicit model/file backup only for supported sources."}

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("target"); p.add_argument("--output"); a=p.parse_args()
    try:
        data=collect(a.target)
        if a.output: rp.save(a.output,data)
        else: print(json.dumps(data,indent=2))
        return 0
    except Exception as e: print("BLOCKED:",e,file=sys.stderr); return 2
if __name__=="__main__": sys.exit(main())

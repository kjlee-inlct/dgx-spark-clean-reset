"""별도 시험 장비에서만 이미지 archive load 검증. 운영 daemon 및 태그 충돌 차단."""
import argparse
import json
import subprocess
import sys
import tarfile
from pathlib import Path
import manager as m
import reset_plan as rp
from backup.data_backup import private_dir,artifact,verify,sha

def trial(directory,index,output,apply=False):
    d=private_dir(directory); manifest=verify(d)
    if index<0 or index>=len(manifest["entries"]): raise ValueError("invalid entry")
    row=manifest["entries"][index]
    if row["coverage"]!="IMAGE_ARCHIVE": raise ValueError("not an image archive")
    source=manifest.get("daemon"); daemon=rp.daemon_identity()
    if not source or not daemon or source==daemon: raise ValueError("separate test Docker daemon required")
    p=artifact(d,row["file"]); target=row["item"]["target"]
    # Require empty test daemon to avoid overwriting existing tags or images.
    def empty():
        for kind in ("container","image","volume"):
            if m.run(m.DOCKER+rp.LISTS[kind],True).stdout.strip(): raise ValueError("test daemon must be empty")
    empty()
    print("PLAN load image on separate EMPTY daemon",daemon,target)
    if not apply: return
    if not m.approve("Dedicated disposable test daemon; load "+target+" "+row["sha256"]):
        raise ValueError("cancelled")
    if rp.daemon_identity()!=daemon or sha(p)!=row["sha256"]: raise ValueError("drift")
    empty()
    subprocess.run(m.DOCKER+["image","load","-i",str(p)],env=m.ENV,check=True,timeout=7200)
    if rp.daemon_identity()!=daemon: raise ValueError("daemon changed")
    info=json.loads(m.run(m.DOCKER+["image","inspect",target],True).stdout)
    if len(info)!=1 or info[0].get("Id")!=target: raise ValueError("restored identity mismatch")
    rp.save(output,{"schema":1,"status":"OBSERVED_IMAGE_LOAD","source_daemon":source,"test_daemon":daemon,
                    "image":target,"archive_sha256":row["sha256"],"manifest_sha256":rp.digest(manifest),
                    "note":"Image ID observed after load; application runtime not tested; no deletion authorization."})
    print("Trial image retained; no automatic deletion.")

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("directory"); p.add_argument("index",type=int); p.add_argument("output"); p.add_argument("--apply",action="store_true")
    a=p.parse_args()
    try: trial(a.directory,a.index,a.output,a.apply); return 0
    except Exception as exc: print("BLOCKED:",exc,file=sys.stderr); return 2

if __name__=="__main__": sys.exit(main())

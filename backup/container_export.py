"""정지된 컨테이너의 merged rootfs 및 inspect 보관 (완전 복구 아님)."""
import argparse
import json
import os
import subprocess
import sys
import manager as m
import reset_plan as rp
from backup.data_backup import private_dir,entry

def capture(target,output):
    before=rp.inspect("container",target)
    daemon=rp.daemon_identity()
    if not daemon: raise ValueError("daemon unavailable")
    if not m.approve("Export stopped container rootfs; mounts excluded "+target): raise ValueError("cancelled")
    d=private_dir(output,True)
    meta=d/"inspect.json"
    rp.save(meta,json.loads(m.run(m.DOCKER+["container","inspect",target],True).stdout))
    p=d/"rootfs.tar"
    with os.fdopen(os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"wb") as f:
        subprocess.run(m.DOCKER+["container","export",target],env=m.ENV,stdout=f,check=True,timeout=7200)
        f.flush(); os.fsync(f.fileno())
    if rp.inspect("container",target)!=before or rp.daemon_identity()!=daemon:
        raise ValueError("container changed")
    rp.save(d/"manifest.json",{"schema":1,"daemon":daemon,"entries":[entry(meta,coverage="METADATA_ONLY"),
        entry(p,coverage="ROOTFS_EXPORT",item=before)]})
    print("Export is not a complete container backup; mounts, image history, runtime configuration recreation excluded.")

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("container"); p.add_argument("output"); a=p.parse_args()
    try: capture(a.container,a.output); return 0
    except Exception as exc: print("BLOCKED:",exc,file=sys.stderr); return 2

if __name__=="__main__": sys.exit(main())

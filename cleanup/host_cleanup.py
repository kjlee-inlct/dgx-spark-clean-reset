"""검토된 캐시/venv 디렉터리 격리 및 복구. 재귀 삭제는 제공하지 않는다."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile
import sys
import manager as m
from core.host_policy import directory,tree_identity

def unused(p):
    # namespace와 권한 한계 때문에 운영자의 전체 프로세스 확인도 요구한다.
    result=subprocess.run(["lsof","+D",str(p)],capture_output=True,text=True,timeout=120)
    if result.returncode!=1 or result.stdout.strip() or result.stderr.strip():
        raise ValueError("directory in use or observation incomplete")

def quarantine(raw,category,apply=False):
    p=directory(raw,category)
    identity=tree_identity(p)
    print("PLAN quarantine",p,identity)
    if not apply: return
    if not m.approve("Stop all users/containers; backup verified; quarantine "+str(p)+str(identity)):
        raise ValueError("cancelled")
    unused(p)
    if directory(raw,category)!=p or tree_identity(p)!=identity: raise ValueError("tree changed")
    q=Path(tempfile.mkdtemp(prefix=".dgx-dir-quarantine-",dir=p.parent))
    dest=q/p.name
    m.log("dir_intent",source=str(p),destination=str(dest),category=category,identity=identity)
    p.rename(dest)
    m.log("dir_done",source=str(p),destination=str(dest),category=category,identity=identity)
    print("Quarantined:",dest,"(space not reclaimed)")

def restore(raw,apply=False):
    p=Path(raw)
    home=Path.home().resolve()
    if os.geteuid()==0 or not p.is_absolute() or p.resolve()!=p or home not in p.parents or not p.parent.name.startswith(".dgx-dir-quarantine-"):
        raise ValueError("invalid quarantine path")
    source=p.parent.parent/p.name
    if source.exists() or source.is_symlink(): raise ValueError("destination exists")
    identity=tree_identity(p)
    rows=[json.loads(x) for x in (m.ROOT/"logs"/"operations.jsonl").read_text().splitlines()]
    if not any(x.get("event")=="dir_done" and x.get("source")==str(source) and x.get("destination")==str(p) and x.get("identity")==identity for x in rows):
        raise ValueError("no matching completed quarantine")
    print("PLAN restore",p,"->",source)
    if not apply: return
    # GNU mv no-clobber protects an existing destination; check postcondition.
    if not m.approve("Restore "+str(p)+str(identity)): raise ValueError("cancelled")
    if tree_identity(p)!=identity or source.exists() or source.is_symlink(): raise ValueError("drift")
    m.log("dir_restore_intent",source=str(p),destination=str(source))
    m.run(["mv","-T","-n","--",str(p),str(source)])
    if p.exists() or not source.is_dir(): raise ValueError("restore not completed")
    m.log("dir_restore_done",source=str(p),destination=str(source))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("category",choices=["cache","venv","restore"])
    p.add_argument("path"); p.add_argument("--apply",action="store_true")
    a=p.parse_args()
    try:
        if a.category=="restore": restore(a.path,a.apply)
        else: quarantine(a.path,a.category,a.apply)
        return 0
    except Exception as exc: print("BLOCKED:",exc,file=sys.stderr); return 2

if __name__=="__main__": sys.exit(main())

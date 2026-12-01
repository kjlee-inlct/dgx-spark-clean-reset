#!/usr/bin/env python3
"""기존 격리 로그의 정확한 파일 복원 또는 영구 삭제. 기본 dry-run."""
import argparse
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import manager as m

def candidate(raw):
    p=Path(raw)
    home=Path.home().resolve()
    if os.geteuid()==0 or not p.is_absolute() or p.resolve()!=p or home not in p.parents:
        raise ValueError("user home canonical path required")
    if not p.parent.name.startswith(".dgx-quarantine-"):
        raise ValueError("not a quarantine directory")
    s=p.lstat()
    if not stat.S_ISREG(s.st_mode) or s.st_uid!=os.getuid() or s.st_nlink!=1 or p.is_mount():
        raise ValueError("unsafe file")
    source=p.parent.parent/p.name
    records=[json.loads(x) for x in (m.ROOT/"logs"/"operations.jsonl").read_text().splitlines()]
    identity=[s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns]
    if not any(x.get("event")=="quarantine_intent" and x.get("source")==str(source)
               and x.get("destination")==str(p) and x.get("identity")==identity for x in records):
        raise ValueError("no matching quarantine identity")
    if any(x in source.parts for x in (".git",".ssh",".config","Workspace","workspace")) or any((d/".git").exists() for d in source.parents):
        raise ValueError("protected path")
    return p,source,identity

def act(raw,purge=False,apply=False):
    p,source,identity=candidate(raw)
    if not purge and (source.exists() or source.is_symlink()):
        raise ValueError("restore destination exists")
    print("PLAN", "PURGE" if purge else "RESTORE",p,"->",source if not purge else "(irreversible)")
    if not apply: return
    if purge: raise ValueError("purge blocked pending global mapping evidence")
    if not m.approve(("PURGE " if purge else "RESTORE ")+str(p)+str(identity)):
        raise ValueError("cancelled")
    if purge:
        if not m.approve("All processes stopped; external backup verified "+str(p)):
            raise ValueError("cancelled")
        result=subprocess.run(["lsof","-t","--",str(p)],capture_output=True,text=True,timeout=30)
        if result.returncode!=1 or result.stdout.strip() or result.stderr.strip():
            raise ValueError("file in use or unknown")
    if candidate(raw)!=(p,source,identity): raise ValueError("identity changed")
    m.log("purge_intent" if purge else "restore_intent",path=str(p),source=str(source))
    if purge: p.unlink()
    else:
        # link fails if destination exists; never overwrite another file.
        os.link(p,source,follow_symlinks=False)
        p.unlink()
    m.log("purge_done" if purge else "restore_done",path=str(p),source=str(source))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["restore","purge"]); p.add_argument("path"); p.add_argument("--apply",action="store_true")
    a=p.parse_args()
    try: act(a.path,a.action=="purge",a.apply); return 0
    except Exception as exc: print("BLOCKED:",exc,file=sys.stderr); return 2

if __name__=="__main__": sys.exit(main())

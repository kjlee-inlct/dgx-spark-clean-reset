"""작업 기록: 독점 생성, 파일 잠금, fsync. 불확실한 작업은 자동 재시도하지 않는다."""
import fcntl
import json
import os
from pathlib import Path
from contextlib import contextmanager
from datetime import datetime,timezone

@contextmanager
def locked(directory):
    d=Path(directory)
    d.mkdir(mode=0o700,exist_ok=True)
    if d.resolve()!=d.absolute() or d.stat().st_uid!=os.getuid() or d.stat().st_mode & 0o077:
        raise ValueError("private session directory required")
    fd=os.open(d/"lock",os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"w") as f:
        fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        yield d

def record(directory,event,**fields):
    fd=os.open(directory/"journal.jsonl",os.O_CREAT|os.O_APPEND|os.O_WRONLY|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"a") as f:
        f.write(json.dumps(dict(event=event,time=datetime.now(timezone.utc).isoformat(),**fields),sort_keys=True)+"\n")
        f.flush(); os.fsync(f.fileno())

def history(directory):
    p=directory/"journal.jsonl"
    if not p.exists(): return []
    if p.is_symlink(): raise ValueError("journal symlink")
    return [json.loads(x) for x in p.read_text().splitlines()]

def progress(rows,plan_hash,count):
    if not rows: return 0
    if rows[0].get("event")!="start" or rows[0].get("plan")!=plan_hash:
        raise ValueError("session belongs to another plan")
    pos=0; pending=False
    for row in rows[1:]:
        event=row.get("event")
        if event=="intent" and not pending and row.get("index")==pos and pos<count: pending=True
        elif event=="done" and pending and row.get("index")==pos: pending=False; pos+=1
        elif event=="verified" and not pending and pos==count: continue
        else: raise ValueError("uncertain or invalid journal; manual reconciliation required")
    if pending: raise ValueError("unfinished intent; manual reconciliation required")
    return pos

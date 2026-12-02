"""격리된 재생성 가능 cache의 제한적 영구 삭제. 일반 모델/venv 트리는 제외."""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import manager as m
import reset_plan as rp
from core import session
from core.host_policy import tree_identity
from cleanup.host_cleanup import unused
from cleanup.space_reclamation import cache_review,space,compare_space

def validate(raw):
    result=cache_review(raw)
    p=Path(result["path"])
    if not p.is_dir() or p.is_symlink() or p.parent.stat().st_uid!=os.getuid() or p.parent.stat().st_mode&0o077:
        raise ValueError("private quarantine directory required")
    if not shutil.rmtree.avoids_symlink_attacks: raise ValueError("fd-based rmtree required")
    # Exclude hardlinked regular files, links to external data, special files.
    import stat
    def onerror(exc): raise exc
    for base,dirs,files in os.walk(p,followlinks=False,onerror=onerror):
        for name in dirs+files:
            x=Path(base)/name; s=x.lstat()
            if x.is_symlink() or (stat.S_ISREG(s.st_mode) and s.st_nlink!=1):
                raise ValueError("links require manual review")
    return p,tree_identity(p),result

def purge(raw,directory,apply=False):
    p,identity,result=validate(raw)
    print("PLAN cache purge",p,result["allocated_bytes_estimate"])
    if not apply: return
    if not m.approve("Regenerable cache only; maintenance window and no external writer; permanently remove "+str(p)+str(identity)):
        raise ValueError("cancelled")
    if p==Path(directory).absolute() or p in Path(directory).absolute().parents:
        raise ValueError("session overlaps target")
    with session.locked(directory) as d:
        if session.history(d) or p==d or p in d.parents: raise ValueError("fresh non-overlapping session required")
        unused(p)
        if not rp.daemon_identity() or m.run(m.DOCKER+["ps","-q","--no-trunc"],True).stdout.strip():
            raise ValueError("Docker must be observable and all containers stopped")
        current=validate(raw)
        if current[:2]!=(p,identity): raise ValueError("tree drift")
        before=space(p.parent)
        session.record(d,"intent",action="cache_purge",path=str(p),identity=identity)
        shutil.rmtree(p)
        if p.exists() or p.is_symlink(): raise ValueError("purge incomplete")
        report={"status":"COMPLETED","path":str(p),"space":compare_space(before,space(p.parent)),
                "overall":"NOT_CERTIFIED","note":"Cache regeneration not tested; no global writer proof"}
        rp.save(d/"report.json",report)
        session.record(d,"done",report="report.json")
        print(json.dumps(report,indent=2))

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("path"); p.add_argument("--session",required=True); p.add_argument("--apply",action="store_true"); a=p.parse_args()
    try: purge(a.path,a.session,a.apply); return 0
    except Exception as e: print("BLOCKED:",e,file=sys.stderr); return 2
if __name__=="__main__": sys.exit(main())

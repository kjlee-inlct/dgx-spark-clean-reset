"""기존 격리 파일의 백업 일치와 실제 할당량 검토. 삭제는 제공하지 않는다."""
import argparse
import json
import os
from pathlib import Path
import sys
import manager as m
import reset_plan as rp
from backup.data_backup import verify,sha
from quarantine_recovery import candidate
from analyzers.namespace_analyzer import observe
from core.host_policy import tree_identity,CACHE_NAMES

def space(path):
    s=os.statvfs(path)
    return {"device":Path(path).stat().st_dev,"available_bytes":s.f_bavail*s.f_frsize,
            "free_bytes":s.f_bfree*s.f_frsize}

def file_review(raw,backup):
    p,source,identity=candidate(raw)
    manifest=verify(backup)
    rows=manifest["entries"]
    if len(rows)!=1 or rows[0]["coverage"]!="HOST_FILE": raise ValueError("single host backup required")
    row=rows[0]
    if row.get("source")!=str(source) or row.get("identity")!=identity or sha(p)!=row["sha256"]:
        raise ValueError("backup does not match quarantined original")
    s=p.stat()
    evidence=observe(p)
    if candidate(raw)!=(p,source,identity) or sha(p)!=row["sha256"] or verify(backup)!=manifest:
        raise ValueError("target or backup drift")
    return {"path":str(p),"original":str(source),"logical_bytes":s.st_size,
            "allocated_bytes":s.st_blocks*512,"filesystem":space(p.parent),
            "backup_manifest":rp.digest(manifest),"evidence":evidence,
            "authorization":"BLOCKED","note":"Allocated bytes are not guaranteed reclaimable bytes."}

def cache_review(raw):
    p=Path(raw); home=Path.home().resolve()
    if os.geteuid()==0 or not p.is_absolute() or p.resolve()!=p or home not in p.parents or not p.parent.name.startswith(".dgx-dir-quarantine-"):
        raise ValueError("canonical user quarantine path required")
    source=p.parent.parent/p.name
    if str(source.relative_to(home)) not in CACHE_NAMES: raise ValueError("not known cache")
    if p.stat().st_uid!=os.getuid(): raise ValueError("foreign owner")
    identity=tree_identity(p)
    rows=[json.loads(x) for x in (m.ROOT/"logs"/"operations.jsonl").read_text().splitlines()]
    if not any(x.get("event")=="dir_done" and x.get("source")==str(source) and x.get("destination")==str(p) and x.get("identity")==identity and x.get("category")=="cache" for x in rows):
        raise ValueError("missing matching quarantine log")
    size=int(m.run(["du","-sx","-B1","--",str(p)],True).stdout.split()[0])
    if tree_identity(p)!=identity: raise ValueError("tree drift")
    return {"path":str(p),"original":str(source),"allocated_bytes_estimate":size,
            "filesystem":space(p.parent),"authorization":"BLOCKED",
            "note":"No recursive purge; backup and global writer evidence not established."}

def compare_space(before,after):
    if before["device"]!=after["device"]: raise ValueError("different filesystem device")
    return {"available_delta_bytes":after["available_bytes"]-before["available_bytes"],
            "free_delta_bytes":after["free_bytes"]-before["free_bytes"],
            "note":"Observed filesystem delta, not attribution to a deletion."}

def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest="action",required=True)
    a=sub.add_parser("file"); a.add_argument("path"); a.add_argument("backup")
    a=sub.add_parser("cache"); a.add_argument("path")
    a=sub.add_parser("space"); a.add_argument("path")
    a=sub.add_parser("compare"); a.add_argument("before"); a.add_argument("after")
    p.add_argument("--output")
    a=p.parse_args()
    try:
        if a.action=="file": data=file_review(a.path,a.backup)
        elif a.action=="cache": data=cache_review(a.path)
        elif a.action=="space": data=space(a.path)
        else: data=compare_space(rp.load(a.before),rp.load(a.after))
        if a.output: rp.save(a.output,data)
        else: print(json.dumps(data,indent=2))
        return 0
    except Exception as e: print("BLOCKED:",e,file=sys.stderr); return 2
if __name__=="__main__": sys.exit(main())

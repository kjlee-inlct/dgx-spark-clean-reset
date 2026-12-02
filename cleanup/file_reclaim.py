"""명시적 사용자 PLE/model 파일의 백업 기반 격리 및 공간 회수.

운영자 maintenance window 확인이 필요한 제한적 실행 경로.
전역 미사용 인증이나 concurrent writer fencing은 제공하지 않는다.
"""
import argparse
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import fcntl
import manager as m
import reset_plan as rp
from backup.data_backup import verify,private_dir,artifact,sha
from cleanup.space_reclamation import space,compare_space
from core import session
from analyzers.ple_analyzer import scan

def category(p):
    if p.suffix.lower() in (".ple",".mmap"): return "ple"
    if p.suffix.lower() in (".gguf",".safetensors"): return "model"
    raise ValueError("only explicit .ple/.mmap/.gguf/.safetensors files; .bin ambiguous")

def source_check(raw,backup,quarantined=False):
    p=Path(raw)
    d=private_dir(backup)
    manifest=verify(d)
    rows=manifest["entries"]
    if len(rows)!=1 or rows[0]["coverage"]!="HOST_FILE": raise ValueError("single host backup required")
    row=rows[0]
    original=Path(row["source"])
    cat=category(original)
    if not quarantined:
        source,identity=m.file_candidate(str(p),cat)
        if source!=original: raise ValueError("backup source mismatch")
    else:
        from quarantine_recovery import candidate
        source,orig,identity=candidate(str(p))
        if orig!=original: raise ValueError("quarantine source mismatch")
        q=source.parent
        if q.stat().st_uid!=os.getuid() or q.stat().st_mode&0o077: raise ValueError("private quarantine required")
    if list(identity)!=row["identity"] or sha(source)!=row["sha256"]: raise ValueError("source identity/content drift")
    if d==source or source in d.parents or d in source.parents: raise ValueError("backup and source overlap")
    if any(x in source.parts for x in (".local","backups","reports","sessions","logs")): raise ValueError("protected path")
    if artifact(d,row["file"]).stat().st_dev==source.stat().st_dev:
        raise ValueError("backup must be on a different filesystem for space recovery")
    return source,original,list(identity),rp.digest(manifest)

def usage(p):
    evidence=scan(target=p)
    if evidence["matches"] or evidence["fd_matches"]: raise ValueError("mapped/open file observed")
    # lsof alone is not proof of global absence. Explicit operator attestation required.
    result=subprocess.run(["lsof","-t","--",str(p)],capture_output=True,text=True,timeout=60)
    if result.returncode!=1 or result.stdout.strip() or result.stderr.strip(): raise ValueError("file in use or lsof incomplete")
    # Docker must be observable and stopped; no automatic service shutdown.
    if not rp.daemon_identity(): raise ValueError("Docker daemon unavailable")
    if m.run(m.DOCKER+["ps","-q","--no-trunc"],True).stdout.strip(): raise ValueError("stop running Docker containers first")
    return {"proc_errors":len(evidence["errors"]),"global_quiescence":"NOT_CERTIFIED"}

def journal_guard(directory,target):
    # One operation per fresh session; interrupted operations never auto-resume.
    if session.history(directory): raise ValueError("existing session; reconcile manually")
    if directory==target or target in directory.parents: raise ValueError("session overlaps target")

def execute(raw,backup,directory,action,apply=False):
    if action not in ("quarantine","purge"): raise ValueError("invalid action")
    initial=source_check(raw,backup,action=="purge")
    p,original,identity,bh=initial
    if Path(directory).absolute()==p or p in Path(directory).absolute().parents:
        raise ValueError("session overlaps target")
    before=space(p.parent)
    print("PLAN",action,p,"allocated bytes",p.stat().st_blocks*512,"backup",bh)
    if not apply: return {"status":"PLAN_ONLY","path":str(p),"backup":bh}
    if not m.approve("Maintenance window: all host users/services stopped, external backup recoverable; "+action+" "+str(p)+bh):
        raise ValueError("cancelled")
    with session.locked(directory) as d:
        journal_guard(d,p)
        evidence=usage(p)
        if source_check(raw,backup,action=="purge")!=initial: raise ValueError("target drift")
        # Hold parent and file descriptors; reject link substitution. Advisory lock only.
        parent=os.open(p.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
        try:
            fd=os.open(p.name,os.O_RDONLY|os.O_NOFOLLOW,dir_fd=parent)
            try:
                fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
                s=os.fstat(fd)
                if [s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns]!=identity or s.st_nlink!=1: raise ValueError("opened identity drift")
                current=os.stat(p.name,dir_fd=parent,follow_symlinks=False)
                if (current.st_dev,current.st_ino)!=(s.st_dev,s.st_ino): raise ValueError("path drift")
                if action=="quarantine":
                    q=Path(tempfile.mkdtemp(prefix=".dgx-quarantine-",dir=p.parent))
                    dest=q/p.name
                    session.record(d,"intent",action=action,path=str(p),destination=str(dest),identity=identity,backup=bh)
                    m.log("quarantine_intent",source=str(p),destination=str(dest),identity=identity)
                    os.rename(p.name,str(dest),src_dir_fd=parent)
                    if dest.stat().st_ino!=s.st_ino or dest.stat().st_dev!=s.st_dev or p.exists(): raise ValueError("quarantine postcondition failed")
                    m.log("quarantine_done",source=str(p),destination=str(dest),identity=identity)
                else:
                    dest=None
                    session.record(d,"intent",action=action,path=str(p),identity=identity,backup=bh)
                    os.unlink(p.name,dir_fd=parent)
                    if os.fstat(fd).st_nlink!=0: raise ValueError("unlink postcondition failed")
                os.fsync(parent)
            finally: os.close(fd)
        finally: os.close(parent)
        after=space(p.parent)
        report={"status":"COMPLETED","action":action,"source":str(original),"target":str(p),
                "destination":str(dest) if dest else None,"backup":bh,"usage":evidence,
                "space":compare_space(before,after),"overall":"NOT_CERTIFIED"}
        rp.save(d/"report.json",report)
        session.record(d,"done",action=action,report="report.json")
        print(report)
        return report

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=["quarantine","purge"]); p.add_argument("path"); p.add_argument("backup"); p.add_argument("--session",required=True); p.add_argument("--apply",action="store_true")
    a=p.parse_args()
    try: execute(a.path,a.backup,a.session,a.action,a.apply); return 0
    except Exception as e: print("BLOCKED:",e,file=sys.stderr); return 2
if __name__=="__main__": sys.exit(main())

"""독립 모델 트리 백업/복원: 내부 상대 심볼릭 링크 지원, 외부 링크 및 mount 차단."""
import argparse
import os
from pathlib import Path
import shutil
import stat
import sys
import hashlib
import json
import manager as m
import reset_plan as rp
from backup.data_backup import private_dir

def inventory(root):
    root=Path(root)
    if root.resolve()!=root or not root.is_dir() or root.is_symlink(): raise ValueError("canonical directory required")
    dev=root.stat().st_dev
    out={}
    def onerror(e): raise e
    for base,dirs,files in os.walk(root,followlinks=False,onerror=onerror):
        for name in sorted(dirs+files):
            p=Path(base)/name; rel=str(p.relative_to(root)); s=p.lstat()
            if name==".git" or s.st_dev!=dev or p.is_mount(): raise ValueError("protected tree or mount")
            if s.st_uid!=os.getuid(): raise ValueError("foreign owner")
            if stat.S_ISLNK(s.st_mode):
                link=os.readlink(p)
                if Path(link).is_absolute() or root not in p.resolve(strict=True).parents: raise ValueError("external/dangling link")
                out[rel]={"kind":"link","target":link}
            elif stat.S_ISDIR(s.st_mode): out[rel]={"kind":"dir"}
            elif stat.S_ISREG(s.st_mode):
                if s.st_mode&0o7000: raise ValueError("special permissions")
                with p.open("rb") as f: digest=hashlib.file_digest(f,"sha256").hexdigest()
                out[rel]={"kind":"file","bytes":s.st_size,"sha256":digest}
            else: raise ValueError("special file")
    return out

def safe_source(path):
    p=Path(path).absolute(); home=Path.home().resolve()
    if os.geteuid()==0 or home not in p.parents or p.resolve()!=p:
        raise ValueError("ordinary user canonical home directory required")
    if any(x in p.relative_to(home).parts for x in (".ssh",".git",".config",".local","Workspace","workspace")):
        raise ValueError("protected path")
    if any((x/".git").exists() for x in (p,*p.parents)): raise ValueError("Git tree protected")
    if p.name not in ("huggingface","models","hub","blobs","snapshots") and not (p/"config.json").is_file():
        raise ValueError("explicit model directory required")
    return p

def backup(source,output):
    p=safe_source(source); out=Path(output).absolute()
    if p==out or p in out.parents: raise ValueError("backup inside source")
    before=inventory(p)
    if not before: raise ValueError("empty source")
    if not m.approve("Quiescent model tree backup "+str(p)): raise ValueError("cancelled")
    d=private_dir(out,True)
    if shutil.disk_usage(d).free<sum(x.get("bytes",0) for x in before.values())+64*1024*1024:
        raise ValueError("insufficient estimated space")
    shutil.copytree(p,d/"tree",symlinks=True)
    if inventory(p)!=before or inventory(d/"tree")!=before: raise ValueError("tree changed or copy mismatch")
    rp.save(d/"manifest.json",{"schema":1,"source":str(p),"entries":before,"coverage":"MODEL_TREE_CONTENT"})
    print("Model content backed up; no delete authorization.")

def verify(directory):
    d=private_dir(directory); manifest=rp.load(d/"manifest.json")
    if manifest.get("schema")!=1 or manifest.get("coverage")!="MODEL_TREE_CONTENT": raise ValueError("invalid model manifest")
    if inventory(d/"tree")!=manifest["entries"]: raise ValueError("backup mismatch")
    return manifest

def restore(directory,output,apply=False):
    d=private_dir(directory); manifest=verify(d)
    out=Path(output).absolute(); home=Path.home().resolve()
    if os.geteuid()==0 or home not in out.parents or out.parent.resolve()!=out.parent or out.exists() or out.is_symlink():
        raise ValueError("new canonical home destination required")
    if any(x in out.relative_to(home).parts for x in (".ssh",".git",".config",".local","Workspace","workspace")) or any((x/".git").exists() for x in out.parents):
        raise ValueError("protected destination")
    if d==out or d in out.parents: raise ValueError("destination inside backup")
    print("PLAN restore model tree",out)
    if not apply: return
    if not m.approve("Restore model tree "+rp.digest(manifest)+" to "+str(out)): raise ValueError("cancelled")
    if verify(d)!=manifest: raise ValueError("backup drift")
    shutil.copytree(d/"tree",out,symlinks=True)
    if inventory(out)!=manifest["entries"]: raise ValueError("restored tree mismatch")
    print("Model contents verified:",out)

def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest="action",required=True)
    a=sub.add_parser("backup"); a.add_argument("source"); a.add_argument("output")
    a=sub.add_parser("verify"); a.add_argument("directory")
    a=sub.add_parser("restore"); a.add_argument("directory"); a.add_argument("output"); a.add_argument("--apply",action="store_true")
    a=p.parse_args()
    try:
        if a.action=="backup": backup(a.source,a.output)
        elif a.action=="verify": print("VERIFIED",len(verify(a.directory)["entries"]),"entries")
        else: restore(a.directory,a.output,a.apply)
        return 0
    except Exception as exc: print("BLOCKED:",exc,file=sys.stderr); return 2
if __name__=="__main__": sys.exit(main())

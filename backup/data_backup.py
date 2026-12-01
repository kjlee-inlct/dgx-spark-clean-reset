"""Docker 이미지 및 단일 호스트 파일 백업. 복구 불완전 유형은 삭제 게이트에서 차단."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tarfile
import manager as m
import reset_plan as rp
from core import planner
from core.policy import load_config

def sha(path):
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def private_dir(path,create=False):
    p=Path(path).absolute()
    if create: p.mkdir(mode=0o700,exist_ok=False)
    s=p.lstat()
    if p.resolve()!=p or not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.getuid() or s.st_mode&0o077:
        raise ValueError("private canonical directory required")
    return p

def artifact(directory,name):
    if not isinstance(name,str) or Path(name).name!=name or name in ("",".",".."):
        raise ValueError("invalid artifact name")
    p=directory/name
    s=p.lstat()
    if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1 or s.st_uid!=os.getuid() or s.st_mode&0o077:
        raise ValueError("unsafe artifact")
    return p

def entry(path,**fields):
    return dict(file=path.name,bytes=path.stat().st_size,sha256=sha(path),**fields)

def image_identity(path,target):
    """Docker save archive의 config digest 및 참조 layer 존재 확인.
    실제 Docker load 및 runtime 복구 시험을 대체하지 않는다."""
    with tarfile.open(path,"r:*") as t:
        members=t.getmembers()
        names={}
        for x in members:
            if x.name in names: raise ValueError("duplicate archive member")
            names[x.name]=x
        manifest=names.get("manifest.json")
        if manifest is None or not manifest.isfile() or manifest.size>4*1024*1024:
            raise ValueError("missing image manifest")
        rows=json.load(t.extractfile(manifest))
        for row in rows:
            config=names.get(row["Config"])
            if config is None or not config.isfile() or config.size>16*1024*1024: continue
            digest="sha256:"+hashlib.sha256(t.extractfile(config).read()).hexdigest()
            if digest!=target: continue
            if all(n in names and names[n].isfile() for n in row["Layers"]):
                return True
    raise ValueError("image identity or layers missing")

def docker_save(plan,config,output):
    planner.validate(plan,config)
    d=private_dir(output,True)
    rows=[]
    for i,item in enumerate(plan["docker"]["items"]):
        kind,target=item["kind"],item["target"]
        if kind!="image":
            # Inspect metadata is useful but is NOT a recoverable data backup.
            p=d/f"{i:04d}-metadata.json"
            raw=m.run(m.DOCKER+[kind,"inspect",target],True).stdout
            rp.save(p,json.loads(raw))
            rows.append(entry(p,item=item,coverage="METADATA_ONLY"))
            continue
        raw=m.run(m.DOCKER+["image","inspect",target],True).stdout
        size=int(json.loads(raw)[0]["Size"])
        if shutil.disk_usage(d).free<size+64*1024*1024:
            raise ValueError("insufficient estimated backup space")
        p=d/f"{i:04d}-image.tar"
        with os.fdopen(os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"wb") as f:
            subprocess.run(m.DOCKER+["image","save",target],env=m.ENV,stdout=f,check=True,timeout=7200)
            f.flush(); os.fsync(f.fileno())
        image_identity(p,target)
        rows.append(entry(p,item=item,coverage="IMAGE_ARCHIVE"))
    planner.validate(plan,config)
    rp.save(d/"manifest.json",{"schema":1,"plan":rp.digest(plan),"daemon":plan["docker"]["daemon"],"entries":rows})
    print("Backup:",d,"Metadata-only items are not eligible for deletion.")

def verify(directory):
    d=private_dir(directory)
    manifest=rp.load(artifact(d,"manifest.json"))
    if manifest.get("schema")!=1 or not isinstance(manifest.get("entries"),list):
        raise ValueError("invalid backup manifest")
    seen=set()
    for row in manifest["entries"]:
        p=artifact(d,row["file"])
        if p.name in seen or p.stat().st_size!=row["bytes"] or sha(p)!=row["sha256"]:
            raise ValueError("duplicate or corrupted artifact")
        seen.add(p.name)
        if row["coverage"]=="IMAGE_ARCHIVE":
            image_identity(p,row["item"]["target"])
        elif row["coverage"]=="VOLUME_ARCHIVE":
            from backup.volume_archive import archive_inventory
            if rp.digest(archive_inventory(p))!=row["inventory_digest"]: raise ValueError("volume inventory mismatch")
        elif row["coverage"] not in ("METADATA_ONLY","HOST_FILE","ROOTFS_EXPORT"):
            raise ValueError("unknown coverage")
    return manifest

def host_save(raw,output):
    """일반 사용자가 소유한 명시적 PLE/모델 단일 파일 복사."""
    source,identity=m.file_candidate(raw,"ple" if Path(raw).suffix.lower() in (".ple",".mmap",".bin") else "model")
    d=private_dir(output,True)
    if shutil.disk_usage(d).free<identity[2]+64*1024*1024:
        raise ValueError("insufficient backup space")
    p=d/"data.bin"
    fd=os.open(source,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd,"rb") as f,os.fdopen(os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"wb") as dest:
        s=os.fstat(f.fileno())
        if (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)!=identity: raise ValueError("source changed")
        shutil.copyfileobj(f,dest,1024*1024)
        dest.flush(); os.fsync(dest.fileno())
        s=os.fstat(f.fileno())
        if (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)!=identity: raise ValueError("source changed")
    if m.file_candidate(raw,"ple" if source.suffix.lower() in (".ple",".mmap",".bin") else "model")[1]!=identity or sha(source)!=sha(p):
        raise ValueError("source drift or copy mismatch")
    rp.save(d/"manifest.json",{"schema":1,"entries":[entry(p,coverage="HOST_FILE",source=str(source),identity=list(identity))]})

def restore_host(directory,output,apply=False):
    manifest=verify(directory)
    rows=manifest["entries"]
    if len(rows)!=1 or rows[0]["coverage"]!="HOST_FILE": raise ValueError("not a host file backup")
    row=rows[0]; d=private_dir(directory); source=artifact(d,row["file"])
    out=Path(output).absolute()
    home=Path.home().resolve()
    if os.geteuid()==0 or home not in out.parents or out.parent.resolve()!=out.parent or not out.parent.is_dir():
        raise ValueError("ordinary user canonical home destination required")
    if any(x in out.parts for x in (".git",".ssh",".config",".local","Workspace","workspace")) or any((p/".git").exists() for p in out.parents):
        raise ValueError("protected destination")
    if out.exists() or out.is_symlink(): raise ValueError("destination exists")
    print("PLAN restore",source,"->",out)
    if not apply: return
    if not m.approve("Restore backup "+row["sha256"]+" to "+str(out)): raise ValueError("cancelled")
    with source.open("rb") as f,os.fdopen(os.open(out,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600),"wb") as dest:
        shutil.copyfileobj(f,dest,1024*1024)
        dest.flush(); os.fsync(dest.fileno())
    if sha(out)!=row["sha256"]: raise ValueError("restore checksum mismatch; inspect partial output")
    print("Restored and checksum verified:",out)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config"); sub=p.add_subparsers(dest="action",required=True)
    a=sub.add_parser("docker"); a.add_argument("plan"); a.add_argument("output")
    a=sub.add_parser("host"); a.add_argument("source"); a.add_argument("output")
    a=sub.add_parser("verify"); a.add_argument("directory")
    a=sub.add_parser("restore-host"); a.add_argument("directory"); a.add_argument("output"); a.add_argument("--apply",action="store_true")
    a=p.parse_args()
    try:
        if a.action=="docker": docker_save(rp.load(a.plan),load_config(a.config),a.output)
        elif a.action=="host": host_save(a.source,a.output)
        elif a.action=="verify": print(json.dumps(verify(a.directory),indent=2))
        else: restore_host(a.directory,a.output,a.apply)
        return 0
    except Exception as exc: print("BLOCKED:",exc,file=sys.stderr); return 2

if __name__=="__main__": sys.exit(main())

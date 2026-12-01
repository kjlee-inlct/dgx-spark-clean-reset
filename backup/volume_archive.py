"""로컬 Docker volume의 읽기 전용 백업과 새 volume 복원 시험.
기존 volume 및 기존 컨테이너는 수정하지 않는다. helper image는 로컬 ID로만 지정한다.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path,PurePosixPath
import re
import subprocess
import sys
import tarfile
import uuid
import manager as m
import reset_plan as rp
from backup.data_backup import private_dir,artifact,entry,verify,sha

def volume_info(name):
    m.docker_command("volume",name)
    rows=json.loads(m.run(m.DOCKER+["volume","inspect",name],True).stdout)
    if len(rows)!=1: raise ValueError("ambiguous volume")
    d=rows[0]
    if d.get("Name")!=name or d.get("Driver")!="local" or d.get("Options") or d.get("Scope")!="local":
        raise ValueError("only plain local volumes supported")
    users=m.run(m.DOCKER+["ps","-aq","--filter","volume="+name],True).stdout.split()
    if users: raise ValueError("volume must have no attached containers, including stopped")
    return d

def helper_id(image):
    if not re.fullmatch(r"sha256:[a-f0-9]{64}",image): raise ValueError("local helper image ID required")
    rows=json.loads(m.run(m.DOCKER+["image","inspect",image],True).stdout)
    if len(rows)!=1 or rows[0].get("Id")!=image: raise ValueError("helper identity mismatch")
    return image

def archive_inventory(file):
    """일반 파일/디렉터리만 지원. 링크, 특수 파일, traversal, 중복을 차단."""
    result={}
    with tarfile.open(file,"r:*") as t:
        for x in t:
            p=PurePosixPath(x.name)
            if p.is_absolute() or ".." in p.parts: raise ValueError("unsafe archive path")
            name=str(p)
            if name in result: raise ValueError("duplicate member")
            if not (x.isfile() or x.isdir()): raise ValueError("unsupported archive member")
            if x.mode & 0o7000 or x.pax_headers: raise ValueError("unsupported special mode or extended metadata")
            result[name]={"kind":"dir" if x.isdir() else "file","mode":x.mode,"uid":x.uid,"gid":x.gid,
                          "size":x.size,"sha256":hashlib.file_digest(t.extractfile(x),"sha256").hexdigest() if x.isfile() else None}
    for name in result:
        for parent in PurePosixPath(name).parents:
            if str(parent) in result and result[str(parent)]["kind"]!="dir": raise ValueError("non-directory parent")
    if not result: raise ValueError("empty archive")
    return result

def helper_command(image,volume,readonly):
    # No network, no host bind, no automatic pull. Trusted GNU tar helper required.
    return m.DOCKER+["run","-i","--rm","--pull","never","--network","none","--read-only",
        "--security-opt","no-new-privileges","--mount",
        "type=volume,source="+volume+",target=/data"+(",readonly,volume-nocopy" if readonly else ",volume-nocopy"),
        "--entrypoint","tar",image]

def capture(image,name,path):
    with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"wb") as f:
        subprocess.run(helper_command(image,name,True)+["-C","/data","-cf","-","."],
                       env=m.ENV,stdout=f,check=True,timeout=7200)
        f.flush(); os.fsync(f.fileno())

def backup(name,image,output):
    before=volume_info(name); helper_id(image)
    daemon=rp.daemon_identity()
    if not daemon: raise ValueError("daemon identity unavailable")
    if not m.approve("Trusted helper and quiescent volume "+name+"; write backup"): raise ValueError("cancelled")
    d=private_dir(output,True)
    p=d/"volume.tar"; capture(image,name,p)
    inventory=archive_inventory(p)
    if volume_info(name)!=before or rp.daemon_identity()!=daemon: raise ValueError("source drift")
    rp.save(d/"manifest.json",{"schema":1,"daemon":daemon,"volume":name,"helper":image,
        "entries":[entry(p,coverage="VOLUME_ARCHIVE",inventory_digest=rp.digest(inventory))]})
    print("Archive captured; no deletion authorization.")

def trial(directory,apply=False):
    d=private_dir(directory)
    manifest=verify(d)
    rows=manifest["entries"]
    if len(rows)!=1 or rows[0]["coverage"]!="VOLUME_ARCHIVE": raise ValueError("not a volume archive")
    row=rows[0]; p=artifact(d,row["file"])
    expected=archive_inventory(p)
    image=helper_id(manifest["helper"])
    daemon=rp.daemon_identity()
    if not daemon: raise ValueError("daemon identity unavailable")
    name="clean-reset-trial-"+uuid.uuid4().hex
    print("PLAN create NEW trial volume",name,"and compare restored file contents")
    if not apply: return
    if not m.approve("Create isolated trial volume "+name): raise ValueError("cancelled")
    if rp.daemon_identity()!=daemon or sha(p)!=row["sha256"]: raise ValueError("backup/daemon drift")
    created=m.run(m.DOCKER+["volume","create","--label","clean-reset.trial=true",name],True).stdout.strip()
    if created!=name: raise ValueError("unexpected volume name")
    print("Trial volume retained for manual inspection:",name)
    with p.open("rb") as f:
        subprocess.run(helper_command(image,name,False)+["-C","/data","--numeric-owner","-xpf","-"],
                       env=m.ENV,stdin=f,check=True,timeout=7200)
    # Re-export and verify actual content and supported metadata; never delete trial automatically.
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        after=Path(tmp)/"restored.tar"; capture(image,name,after)
        if archive_inventory(after)!=expected: raise ValueError("round-trip mismatch")
    if rp.daemon_identity()!=daemon: raise ValueError("daemon drift")
    rp.save(d/("trial-"+name+".json"),{"schema":1,"status":"OBSERVED_ROUNDTRIP","volume":name,
        "source_daemon":manifest["daemon"],"source_volume":manifest["volume"],"manifest_sha256":rp.digest(manifest),
        "daemon":daemon,"archive_sha256":row["sha256"],"inventory_digest":rp.digest(expected)})
    print("Round-trip observed; original volume untouched; trial retained.")

def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest="action",required=True)
    a=sub.add_parser("backup"); a.add_argument("volume"); a.add_argument("helper"); a.add_argument("output")
    a=sub.add_parser("trial"); a.add_argument("directory"); a.add_argument("--apply",action="store_true")
    a=p.parse_args()
    try:
        if a.action=="backup": backup(a.volume,a.helper,a.output)
        else: trial(a.directory,a.apply)
        return 0
    except Exception as exc: print("BLOCKED:",exc,file=sys.stderr); return 2

if __name__=="__main__": sys.exit(main())

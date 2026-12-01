"""검증된 설정 백업과 현재 파일의 비교. 자동 덮어쓰기 금지."""
import argparse
import hashlib
from pathlib import Path,PurePosixPath
import tarfile
import json
import re

PREFIXES=("etc/sysctl.d/","etc/default/grub.d/","etc/modprobe.d/","etc/profile.d/","etc/systemd/system/","etc/docker/")
EXACT={"etc/fstab","etc/default/grub"}
LIMIT=4*1024*1024

def allowed(name):
    p=PurePosixPath(name)
    return not p.is_absolute() and ".." not in p.parts and (name in EXACT or name.startswith(PREFIXES))

def compare(directory,root=Path("/")):
    archive=directory/"settings.tar.gz"
    manifest=(directory/"SHA256SUMS").read_text().split()
    if len(manifest)!=2 or manifest[1]!="settings.tar.gz" or not re.fullmatch("[a-f0-9]{64}",manifest[0]):
        raise ValueError("invalid checksum manifest")
    with archive.open("rb") as f:
        h=hashlib.file_digest(f,"sha256").hexdigest()
    if h!=manifest[0]: raise ValueError("backup checksum mismatch")
    result=[]
    with tarfile.open(archive,"r:gz") as tar:
        seen=set()
        for member in tar:
            if not allowed(member.name) or not member.isfile(): continue
            if member.name in seen: raise ValueError("duplicate backup member")
            seen.add(member.name)
            path=root/member.name
            if member.size>LIMIT or path.resolve()!=path or (path.exists() and not path.is_file()):
                result.append({"path":member.name,"status":"UNVERIFIED"}); continue
            data=tar.extractfile(member).read(LIMIT+1)
            try:
                with path.open("rb") as f: current=f.read(LIMIT+1)
                status="UNVERIFIED" if len(current)>LIMIT else ("SAME" if current==data else "CHANGED")
            except FileNotFoundError: status="MISSING"
            except OSError: status="UNVERIFIED"
            result.append({"path":member.name,"status":status})
    return {"files":result,"note":"Checksum is integrity only, not factory provenance. No extraction or writes; newly added files not identified."}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("backup",type=Path)
    a=p.parse_args()
    try: print(json.dumps(compare(a.backup),indent=2)); return 0
    except Exception as exc: print("BLOCKED:",exc); return 2

if __name__=="__main__": raise SystemExit(main())

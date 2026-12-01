"""검증된 백업에서 정확한 설정 파일만 별도 staging 디렉터리에 추출.
실제 /etc 변경, sysctl 적용, GRUB 갱신 및 mount 조작은 수행하지 않는다."""
import argparse
import hashlib
import os
from pathlib import Path
import tarfile
import sys
from recovery.settings_recovery import allowed,LIMIT
from core.engine import backup_digest

def stage(backup,name,output):
    if not allowed(name): raise ValueError("protected or invalid path")
    digest=backup_digest(backup)
    with tarfile.open(Path(backup)/"settings.tar.gz","r:gz") as tar:
        matches=[x for x in tar if x.name==name]
        if len(matches)!=1 or not matches[0].isfile() or matches[0].size>LIMIT:
            raise ValueError("missing, duplicate or unsupported member")
        data=tar.extractfile(matches[0]).read(LIMIT+1)
    if len(data)>LIMIT or backup_digest(backup)!=digest: raise ValueError("backup changed")
    out=Path(output)
    # Stage only inside newly created private directory, never overwrite a system path.
    if os.geteuid()==0 or Path.home().resolve() not in out.absolute().parents or out.absolute().resolve()!=out.absolute():
        raise ValueError("ordinary user staging path inside home required")
    out.mkdir(mode=0o700,parents=False,exist_ok=False)
    fd=os.open(out/"candidate",os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,"wb") as f: f.write(data)
    print("Staged:",out/"candidate","SHA256:",hashlib.sha256(data).hexdigest())
    print("Manual review and administrator installation required; no live settings modified.")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("backup"); p.add_argument("member"); p.add_argument("output")
    a=p.parse_args()
    try: stage(a.backup,a.member,a.output); return 0
    except Exception as exc: print("BLOCKED:",exc,file=sys.stderr); return 2

if __name__=="__main__": sys.exit(main())

"""설정 파일의 배포 패키지 소유권 및 사용자 변경 후보 조사."""
import argparse
import json
from pathlib import Path
import sys
import manager as m
import reset_plan as rp
from analyzers.system_analyzer import kernel,services,memory

ROOTS=("/etc/sysctl.d","/etc/default/grub.d","/etc/systemd/system","/etc/modprobe.d")
EXACT=("/etc/fstab","/etc/default/grub","/etc/sysctl.conf")

def ownership(path):
    try:
        output=m.run(["dpkg-query","-S",str(path)],True).stdout.strip()
        return {"status":"PACKAGE_QUERY_MATCH","value":output}
    except Exception as e: return {"status":"UNVERIFIED","error":str(e)}

def inspect():
    rows=[]
    for p in [Path(x) for x in EXACT]+[p for root in ROOTS for p in Path(root).glob("*")]:
        try:
            if p.is_symlink():
                rows.append({"path":str(p),"link":str(p.readlink()),"status":"LINK_REVIEW"}); continue
            if not p.is_file(): continue
            rows.append({"path":str(p),"ownership":ownership(p),"status":"REVIEW_REQUIRED"})
        except OSError as e: rows.append({"path":str(p),"status":"UNVERIFIED","error":str(e)})
    return {"files":rows,"kernel":kernel(),"services":services(),"memory":memory(),
            "authorization":"BLOCKED","note":"Package ownership does not establish factory defaults; no live changes."}

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("--output"); a=p.parse_args()
    try:
        data=inspect()
        if a.output: rp.save(a.output,data)
        else: print(json.dumps(data,indent=2))
        return 0
    except Exception as e: print("BLOCKED:",e,file=sys.stderr); return 2
if __name__=="__main__": sys.exit(main())

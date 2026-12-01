"""Container export archive의 별도 daemon import 시험. 원본 container 복구와 동일하지 않음."""
import argparse
import json
import subprocess
import sys
import manager as m
import reset_plan as rp
from backup.data_backup import private_dir,artifact,verify,sha

def trial(directory,output,apply=False):
    d=private_dir(directory); manifest=verify(d)
    rows=[x for x in manifest["entries"] if x["coverage"]=="ROOTFS_EXPORT"]
    if len(rows)!=1: raise ValueError("one rootfs archive required")
    row=rows[0]; p=artifact(d,row["file"])
    daemon=rp.daemon_identity()
    if not daemon or not manifest.get("daemon") or daemon==manifest["daemon"]: raise ValueError("separate test daemon required")
    def empty():
        for kind in ("container","image","volume"):
            if m.run(m.DOCKER+rp.LISTS[kind],True).stdout.strip(): raise ValueError("test daemon must be empty")
    empty()
    print("PLAN import rootfs without executing original entrypoint")
    if not apply: return
    if not m.approve("Disposable separate daemon; import "+row["sha256"]): raise ValueError("cancelled")
    if rp.daemon_identity()!=daemon or sha(p)!=row["sha256"]: raise ValueError("drift")
    empty()
    out=subprocess.run(m.DOCKER+["image","import",str(p)],env=m.ENV,text=True,capture_output=True,check=True,timeout=7200)
    target=out.stdout.strip()
    m.docker_command("image",target)
    data=json.loads(m.run(m.DOCKER+["image","inspect",target],True).stdout)
    if len(data)!=1 or data[0].get("Id")!=target or rp.daemon_identity()!=daemon: raise ValueError("import identity mismatch")
    rp.save(output,{"schema":1,"status":"OBSERVED_ROOTFS_IMPORT","source_daemon":manifest["daemon"],"test_daemon":daemon,
                    "manifest_sha256":rp.digest(manifest),"archive_sha256":row["sha256"],"imported_image":target,
                    "note":"Import only; no runtime configuration, mount data or container recreation verification."})
    print("Imported image retained. Container deletion BLOCKED.")

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("directory"); p.add_argument("output"); p.add_argument("--apply",action="store_true")
    a=p.parse_args()
    try: trial(a.directory,a.output,a.apply); return 0
    except Exception as e: print("BLOCKED:",e,file=sys.stderr); return 2
if __name__=="__main__": sys.exit(main())

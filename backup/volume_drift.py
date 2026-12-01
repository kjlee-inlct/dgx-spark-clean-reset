"""백업과 현재 volume 내용을 비교한다. 삭제 권한은 부여하지 않는다."""
import argparse
from pathlib import Path
import sys
import tempfile
import manager as m
import reset_plan as rp
from backup import volume_archive as va
from backup.data_backup import private_dir,verify
from core.restore_evidence import volume_evidence

def compare(directory,report_name,apply=False):
    d=private_dir(directory); manifest=verify(d)
    rows=manifest["entries"]
    if len(rows)!=1 or rows[0]["coverage"]!="VOLUME_ARCHIVE":
        raise ValueError("not a volume archive")
    row=rows[0]; evidence=volume_evidence(d,manifest,row,report_name)
    name=manifest["volume"]; image=va.helper_id(manifest["helper"])
    daemon=rp.daemon_identity()
    if not daemon or daemon!=manifest["daemon"]: raise ValueError("source daemon mismatch")
    before=va.volume_info(name)
    print("PLAN read-only volume comparison",name)
    if not apply: return
    if not m.approve("Quiescent source; run trusted read-only helper "+name):
        raise ValueError("cancelled")
    if rp.daemon_identity()!=daemon or va.volume_info(name)!=before: raise ValueError("source drift")
    with tempfile.TemporaryDirectory(dir=d) as tmp:
        p=Path(tmp)/"current.tar"
        va.capture(image,name,p)
        current=rp.digest(va.archive_inventory(p))
    if rp.daemon_identity()!=daemon or va.volume_info(name)!=before or verify(d)!=manifest or volume_evidence(d,manifest,row,report_name)!=evidence:
        raise ValueError("source or backup drift")
    if current!=row["inventory_digest"]: raise ValueError("volume content drift")
    print("OBSERVED_CONTENT_MATCH; external writers and subsequent changes not excluded; deletion BLOCKED")

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("directory"); p.add_argument("report"); p.add_argument("--apply",action="store_true")
    a=p.parse_args()
    try: compare(a.directory,a.report,a.apply); return 0
    except Exception as exc: print("BLOCKED:",exc,file=sys.stderr); return 2
if __name__=="__main__": sys.exit(main())

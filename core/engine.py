"""검토된 계획 실행. 실제 백업 증거 및 명시적 승인 없이 변경하지 않는다."""
import hashlib
from pathlib import Path
import subprocess
import manager as m
import reset_plan as rp
from core import planner,session,backup_gate

def backup_digest(directory):
    d=Path(directory)
    archive=d/"settings.tar.gz"
    expected=(d/"SHA256SUMS").read_text().split()
    if len(expected)!=2 or expected[1]!="settings.tar.gz": raise ValueError("invalid backup manifest")
    with archive.open("rb") as f:
        actual=hashlib.file_digest(f,"sha256").hexdigest()
    if actual!=expected[0]: raise ValueError("backup checksum mismatch")
    # settings backup is not Docker data backup.
    return actual

def run_plan(plan,config,directory,backup=None,apply=False,resume=False,data_backup=None):
    ph=rp.digest(plan)
    items=plan["docker"]["items"]
    print("PLAN",ph,"scope:",plan["scope"])
    if not apply:
        planner.validate(plan,config)
        if backup is not None: backup_digest(backup)
        if data_backup is not None: backup_gate.check(plan,data_backup)
        print("DRY-RUN: no cleanup performed; supplied backups checked"); return
    if backup is None: raise ValueError("settings backup required")
    if plan.get("mode") not in ("custom","docker-only") or not items or any(x["kind"]!="image" for x in items):
        raise ValueError("apply restricted to explicit custom/docker-only image plans")
    bh=backup_digest(backup)
    if data_backup is None: raise ValueError("data backup required")
    dh=backup_gate.check(plan,data_backup)
    with session.locked(directory) as d:
        rows=session.history(d)
        if rows and not resume: raise ValueError("existing session; use --resume after review")
        pos=session.progress(rows,ph,len(items))
        if rows and (rows[0].get("backup")!=bh or rows[0].get("data_backup")!=dh): raise ValueError("backup changed")
        before=planner.validate(plan,config,items[pos:])
        existing={(x["kind"],x["target"]) for x in before["resources"]}
        if any((x["kind"],x["target"]) in existing for x in items[:pos]):
            raise ValueError("completed target reappeared")
        print("Image archive, restore evidence and settings checksum verified; operator dependency review required.")
        if not m.approve("Wizard "+ph+" separate data backup and dependencies reviewed"):
            raise ValueError("cancelled")
        if not rows:
            rp.save(d/"before.json",rp.snapshot())
            session.record(d,"start",plan=ph,backup=bh,data_backup=dh)
        for i in range(pos,len(items)):
            planner.validate(plan,config,items[i:])
            if backup_digest(backup)!=bh: raise ValueError("settings backup drift")
            if backup_gate.check(plan,data_backup)!=dh: raise ValueError("data backup drift")
            item=items[i]
            session.record(d,"intent",index=i,item=item)
            m.run(m.docker_command(item["kind"],item["target"]))
            session.record(d,"done",index=i)
        after=rp.snapshot()
        diff=rp.compare(rp.load(d/"before.json"),after)
        final=planner.validate(plan,config,[])
        existing={(x["kind"],x["target"]) for x in final["resources"]}
        absent=not any((x["kind"],x["target"]) in existing for x in items)
        observed=final.get("status")=="OBSERVED"
        verify=subprocess.run(["bash",str(m.ROOT/"verify.sh")],capture_output=True,text=True,timeout=120)
        report={"plan":ph,"selected_docker_removed":absent and observed,"comparison":diff,
                "basic_verify_rc":verify.returncode,"basic_verify_output":verify.stdout,
                "manual_pending":plan["manual_pending"],"overall":"NOT_CERTIFIED"}
        import tempfile
        fd,path=tempfile.mkstemp(prefix="report-",suffix=".json",dir=d)
        import os
        os.close(fd); os.unlink(path)
        rp.save(path,report)
        print("Report:",path)
        if not absent or not observed or verify.returncode: raise ValueError("verification incomplete")
        session.record(d,"verified",report=Path(path).name)

"""관측 가능한 PID/mount namespace, 파일 매핑 및 Docker PID 연결 조사."""
import argparse
import json
import os
from pathlib import Path
import sys
from collections import Counter
import datetime
import subprocess
import stat
import manager as m
import reset_plan as rp
from analyzers.ple_analyzer import scan,scan_error

def namespaces(proc=Path("/proc")):
    rows=[]; errors=[]
    for p in proc.iterdir():
        if not p.name.isdecimal(): continue
        try:
            rows.append({"pid":int(p.name),"pid_ns":os.readlink(p/"ns/pid"),
                         "mount_ns":os.readlink(p/"ns/mnt")})
        except OSError as e: errors.append(scan_error(p.name,"namespace",e))
    return {"processes":rows,"errors":errors,"complete":False,
            "pids_seen":len(rows)+len(errors),"pids_read":len(rows),
            "error_counts":dict(Counter(e["kind"] for e in errors))}

def docker_pids():
    out=[]
    ids=m.run(m.DOCKER+["ps","-q","--no-trunc"],True).stdout.split()
    for target in ids:
        data=json.loads(m.run(m.DOCKER+["container","inspect",target],True).stdout)
        if len(data)!=1 or data[0].get("Id")!=target: raise ValueError("container identity mismatch")
        d=data[0]
        out.append({"id":target,"pid":d.get("State",{}).get("Pid"),"mounts":d.get("Mounts",[])})
    return out

def lsof_observation(target):
    """Independent read-only open-file observation; absence is not proof."""
    try:
        result=subprocess.run(["lsof","-t","--",str(target)],env=m.ENV,
                              capture_output=True,text=True,timeout=60,check=False)
    except (OSError,subprocess.SubprocessError) as exc:
        return {"status":"UNVERIFIED","error":str(exc),"pids":[]}
    lines=result.stdout.split()
    pids=sorted({int(x) for x in lines if x.isdecimal() and int(x)>0})
    if result.stderr.strip() or any(not x.isdecimal() or int(x)<=0 for x in lines):
        status="PARTIAL" if pids else "UNVERIFIED"
    elif result.returncode==0 and pids:
        status="OPEN_OBSERVED"
    elif result.returncode==1 and not lines:
        status="NOT_OBSERVED"
    else:
        status="UNVERIFIED"
    return {"status":status,"returncode":result.returncode,"pids":pids,"stderr":result.stderr.strip(),
            "complete":False}

def observe(target):
    p=Path(target)
    if not p.is_absolute() or p.resolve()!=p: raise ValueError("canonical absolute file required")
    s=p.stat()
    if not stat.S_ISREG(s.st_mode): raise ValueError("regular file required")
    before=(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)
    ns=namespaces()
    evidence=scan(target=p,detailed=True)
    lsof=lsof_observation(p)
    try: containers={"status":"OBSERVED","value":docker_pids()}
    except Exception as e: containers={"status":"UNVERIFIED","error":str(e)}
    s=p.stat()
    after=(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)
    status="IN_USE_OBSERVED" if evidence["matches"] or evidence["fd_matches"] or lsof.get("pids") else "NOT_OBSERVED"
    if before!=after: status="TARGET_DRIFT"
    return {"status":status,"target":str(p),"identity":list(before),"namespaces":ns,
            "captured_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"effective_uid":os.geteuid(),
            "mapping":evidence,"lsof":lsof,"containers":containers,"complete":False,
            "authorization":"BLOCKED","note":"Visible PID namespace only; no proof of global quiescence."}

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("target"); p.add_argument("--output")
    a=p.parse_args()
    try:
        result=observe(a.target)
        if a.output: rp.save(a.output,result)
        else: print(json.dumps(result,indent=2))
        return 0
    except Exception as e: print("BLOCKED:",e,file=sys.stderr); return 2
if __name__=="__main__": sys.exit(main())

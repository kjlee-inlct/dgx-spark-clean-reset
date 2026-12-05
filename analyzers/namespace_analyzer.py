"""관측 가능한 PID/mount namespace, 파일 매핑 및 Docker PID 연결 조사."""
import argparse
import errno
import json
import os
from pathlib import Path
import sys
from collections import Counter
import datetime
import time
import math
import subprocess
import stat
import re
import manager as m
import reset_plan as rp
from analyzers.ple_analyzer import scan,scan_error,scan_many,file_identity,pid_start_time

def namespaces(proc=Path("/proc")):
    rows=[]; errors=[]; seen=0
    for p in sorted((p for p in proc.iterdir() if p.name.isdecimal()),key=lambda p:int(p.name)):
        seen+=1
        row={"pid":int(p.name),"start_before":None,"start_after":None,
             "pid_ns":None,"mount_ns":None,"nspid":None}
        first_error=len(errors)
        for field,reader in (
            ("start_before",lambda:pid_start_time(p)),
            ("pid_ns",lambda:os.readlink(p/"ns/pid")),
            ("mount_ns",lambda:os.readlink(p/"ns/mnt")),
            ("nspid",lambda:read_nspid(p)),
            ("start_after",lambda:pid_start_time(p))):
            try: row[field]=reader()
            except (OSError,ValueError) as exc: errors.append(scan_error(p.name,field,exc))
        row["stable"]=row["start_before"] is not None and row["start_before"]==row["start_after"]
        if row["start_before"] is not None and row["start_after"] is not None and not row["stable"]:
            errors.append(scan_error(p.name,"namespace PID identity",OSError(errno.ESRCH,"PID changed")))
        row["status"]="OBSERVED" if row["stable"] and len(errors)==first_error else "PARTIAL"
        rows.append(row)
    return {"processes":rows,"errors":errors,"complete":False,
            "pids_seen":seen,"pids_read":sum(r["status"]=="OBSERVED" for r in rows),
            "observed_pid_namespaces":sorted({r["pid_ns"] for r in rows if r["status"]=="OBSERVED"}),
            "observed_mount_namespaces":sorted({r["mount_ns"] for r in rows if r["status"]=="OBSERVED"}),
            "unobserved_scope":"UNKNOWN_OUTSIDE_VISIBLE_PID_NAMESPACE",
            "error_counts":dict(Counter(e["kind"] for e in errors))}

def read_nspid(p):
    for line in (p/"status").read_text().splitlines():
        if line.startswith("NSpid:"):
            values=[int(v) for v in line.split()[1:]]
            if values and all(v>0 for v in values): return values
            raise ValueError("invalid NSpid")
    raise ValueError("NSpid unavailable")

def parse_mountinfo(raw):
    """Keep namespace-local mount identity; source is a hint, not host backing proof."""
    rows={}
    def unescape(value):
        return re.sub(r"\\(040|011|012|134)",lambda m:chr(int(m.group(1),8)),value)
    for line in raw.splitlines():
        left,sep,right=line.partition(" - ")
        fields=left.split(); tail=right.split()
        if not sep or len(fields)<6 or len(tail)!=3: raise ValueError("invalid mountinfo")
        mount,parent=int(fields[0]),int(fields[1])
        device=[int(x) for x in fields[2].split(":")]
        if mount<=0 or parent<=0 or len(device)!=2 or min(device)<0 or mount in rows:
            raise ValueError("invalid or duplicate mount identity")
        rows[mount]={"mount_id":mount,"parent_id":parent,"device":device,
                     "root":unescape(fields[3]),"mount_point":unescape(fields[4]),
                     "filesystem":tail[0],"source":unescape(tail[1])}
    return rows

def correlate_fd_mounts(mapping,scope,proc=Path("/proc"),cache=None):
    """Re-read relevant PID scope only; no namespace entry or backing-path assertion."""
    if cache is None: cache={}
    candidates={r["pid"]:r for r in scope.get("processes",[]) if r.get("status")=="OBSERVED"}
    for fd in mapping.get("fd_matches",[]):
        fd["mount_correlation"]={"status":"UNVERIFIED"}
        pid=fd.get("pid"); start=fd.get("pid_start_time"); row=candidates.get(pid)
        if (not row or start is None or row.get("start_before")!=start
                or fd.get("mount_id_status")!="OBSERVED"): continue
        p=proc/str(pid); key=(pid,start,row["mount_ns"])
        if key not in cache:
            try:
                if pid_start_time(p)!=start or os.readlink(p/"ns/mnt")!=row["mount_ns"]:
                    raise OSError(errno.ESRCH,"mount scope changed")
                table=parse_mountinfo((p/"mountinfo").read_text())
                if pid_start_time(p)!=start or os.readlink(p/"ns/mnt")!=row["mount_ns"]:
                    raise OSError(errno.ESRCH,"mount scope changed")
                cache[key]={"table":table}
            except (OSError,ValueError) as exc:
                cache[key]={"error":scan_error(pid,"mountinfo",exc)}
        observed=cache[key]
        if "error" in observed:
            fd["mount_correlation"]["error"]=observed["error"]
            continue
        mount=observed["table"].get(fd["mount_id"])
        if mount and mount["device"]==fd.get("device"):
            fd["mount_correlation"]={"status":"NAMESPACE_MOUNT_MATCH_OBSERVED",
                "mount_namespace":row["mount_ns"],"mount":mount,"host_backing_path":"UNVERIFIED"}
    return mapping

def docker_pids():
    out=[]
    ids=m.run(m.DOCKER+["ps","-q","--no-trunc"],True).stdout.split()
    for target in ids:
        data=json.loads(m.run(m.DOCKER+["container","inspect",target],True).stdout)
        if len(data)!=1 or data[0].get("Id")!=target: raise ValueError("container identity mismatch")
        d=data[0]
        out.append({"id":target,"pid":d.get("State",{}).get("Pid"),"mounts":d.get("Mounts",[])})
    return out

LSOF_TARGET_TIMEOUT=60
LSOF_BATCH_BUDGET=120

def lsof_observation(target,timeout=LSOF_TARGET_TIMEOUT):
    """Independent read-only open-file observation; absence is not proof."""
    if timeout<=0:
        return {"status":"NOT_RUN","reason":"LSOF_BUDGET_EXHAUSTED","pids":[],"complete":False}
    try:
        result=subprocess.run(["lsof","-t","--",str(target)],env=m.ENV,
                              capture_output=True,text=True,timeout=timeout,check=False)
    except subprocess.TimeoutExpired as exc:
        # TimeoutExpired output can be bytes even with text=True.
        def decoded(value):
            return value.decode("utf-8",errors="replace") if isinstance(value,bytes) else (value or "")
        stdout=decoded(exc.stdout)
        # An interrupted last line may be a truncated PID. Accept only complete lines.
        lines=stdout.splitlines() if stdout.endswith("\n") else stdout.split("\n")[:-1]
        pids=sorted({int(x) for x in lines if x.isascii() and x.isdecimal() and int(x)>0})
        return {"status":"TIMEOUT","pids":pids,"stderr":decoded(exc.stderr).strip(),
                "partial_stdout":stdout,"complete":False}
    except (OSError,subprocess.SubprocessError) as exc:
        return {"status":"UNVERIFIED","error":str(exc),"pids":[],"complete":False}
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

def observation_status(mapping,lsof):
    """Positive evidence wins; skipped or failed LSOF is not negative evidence."""
    if mapping["matches"] or mapping["fd_matches"] or lsof.get("pids"):
        return "IN_USE_OBSERVED"
    if lsof.get("status")!="NOT_OBSERVED":
        return "UNVERIFIED"
    return "NOT_OBSERVED"

def observe(target):
    p=Path(target)
    if not p.is_absolute() or p.resolve()!=p: raise ValueError("canonical absolute file required")
    s=p.stat()
    if not stat.S_ISREG(s.st_mode): raise ValueError("regular file required")
    before=(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)
    ns=namespaces()
    evidence=scan(target=p,detailed=True)
    correlate_fd_mounts(evidence,ns)
    lsof=lsof_observation(p)
    try: containers={"status":"OBSERVED","value":docker_pids()}
    except Exception as e: containers={"status":"UNVERIFIED","error":str(e)}
    s=p.stat()
    after=(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)
    status=observation_status(evidence,lsof)
    if before!=after: status="TARGET_DRIFT"
    return {"status":status,"target":str(p),"identity":list(before),"namespaces":ns,
            "captured_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"effective_uid":os.geteuid(),
            "mapping":evidence,"lsof":lsof,"containers":containers,"complete":False,
            "authorization":"BLOCKED","note":"Visible PID namespace only; no proof of global quiescence."}


def observe_many(targets,lsof_budget=LSOF_BATCH_BUDGET):
    """Read-only batch observation with isolated target failures and shared scope."""
    if (type(lsof_budget) not in (int,float) or lsof_budget<0
            or (isinstance(lsof_budget,float) and not math.isfinite(lsof_budget))):
        raise ValueError("LSOF budget must be a finite nonnegative number")
    lsof_budget=min(lsof_budget,LSOF_BATCH_BUDGET)
    targets=list(targets)
    started=datetime.datetime.now(datetime.timezone.utc).isoformat()
    valid=[]; invalid={}
    for raw in targets:
        p=Path(raw)
        try:
            if not p.is_absolute() or p.resolve()!=p:
                raise ValueError("canonical absolute file required")
            valid.append(str(p))
        except (OSError,ValueError,RuntimeError) as exc:
            invalid[str(raw)]={"status":"UNVERIFIED","error":str(exc)}
    batch=scan_many(valid)
    ns=namespaces() if batch["targets"] else {"complete":False,"errors":[]}
    try: containers={"status":"OBSERVED","value":docker_pids()} if batch["targets"] else {"status":"NOT_RUN"}
    except Exception as exc: containers={"status":"UNVERIFIED","error":str(exc)}
    results={}; mount_cache={}
    lsof_started=time.monotonic()
    lsof_deadline=lsof_started+max(0,min(lsof_budget,LSOF_BATCH_BUDGET))
    for name,row in batch["targets"].items():
        remaining=lsof_deadline-time.monotonic()
        lsof=lsof_observation(name,timeout=min(LSOF_TARGET_TIMEOUT,remaining)) if remaining>0 else {
            "status":"NOT_RUN","reason":"LSOF_BUDGET_EXHAUSTED","pids":[],"complete":False}
        mapping=row["mapping"]
        correlate_fd_mounts(mapping,ns,cache=mount_cache)
        status=observation_status(mapping,lsof)
        after=None
        try: after=file_identity(name)
        except (OSError,ValueError) as exc: row["identity_error"]=scan_error("target","identity final",exc)
        if row["identity_status"]!="MATCHED" or after!=row["identity"]:
            status="TARGET_DRIFT"
        results[name]={"status":status,"target":name,"identity":row["identity"],
                       "identity_after_scan":row["identity_after"],"identity_after":after,
                       "identity_error":row["identity_error"],"namespaces":ns,
                       "captured_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),
                       "effective_uid":os.geteuid(),"mapping":mapping,"lsof":lsof,
                       "containers":containers,"complete":False,"authorization":"BLOCKED",
                       "note":"Shared visible PID scan; independent LSOF and namespace snapshots are not atomic."}
    for name,error in batch["invalid"].items():
        invalid[name]={"status":"UNVERIFIED","error":error}
    for name,row in invalid.items():
        results[name]={**row,"complete":False,"authorization":"BLOCKED"}
    target_rows=[{"path":str(raw),"evidence":results[str(raw)]} for raw in targets]
    shared_summary=batch["shared_scan"]
    coverage={"lsof_budget_seconds":max(0,min(lsof_budget,LSOF_BATCH_BUDGET)),
              "lsof_phase_elapsed_seconds":round(time.monotonic()-lsof_started,3),
              "selected_paths":len(target_rows),"distinct_paths":len(results),
              "valid_paths":len(batch["targets"]),"invalid_paths":len(invalid),
              "status_counts":dict(Counter(r["evidence"]["status"] for r in target_rows)),
              "target_identity_drift_count":sum(r["status"]=="TARGET_DRIFT" for r in results.values()),
              "lsof_status_counts":dict(Counter(r.get("lsof",{}).get("status","NOT_RUN") for r in results.values())),
              "namespace_scope":{"pids_seen":ns.get("pids_seen"),"pids_read":ns.get("pids_read"),
                                 "error_counts":ns.get("error_counts"),"complete":False},
              "mountinfo_cached_error_events":sum("error" in v for v in mount_cache.values()),
              "docker_status":containers.get("status","UNVERIFIED"),
              "shared_scan_status":"OBSERVED" if shared_summary is not None else "NOT_RUN",
              "complete":False,
              "note":"Path counts and shared PID/namespace observations have different denominators; not an atomic snapshot."}
    return {"targets":target_rows,
            "shared_scan":shared_summary,"observation_coverage":coverage,"started_at":started,
            "finished_at":datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "effective_uid":os.geteuid(),"scope":"visible PID namespace",
            "complete":False,"authorization":"BLOCKED"}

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

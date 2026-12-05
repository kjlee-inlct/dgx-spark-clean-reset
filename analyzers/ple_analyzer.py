"""파일 매핑 후보 및 명시적 파일의 device/inode 기반 조사."""
import os
import errno
from pathlib import Path
import re
import stat
from collections import Counter

HEADER=re.compile(r"^[0-9a-f]+-[0-9a-f]+\s+")
METRICS={"Size","Rss","Pss","Shared_Clean","Shared_Dirty","Private_Clean","Private_Dirty","Swap"}

def parse_maps(text, smaps=False):
    """maps/smaps의 매핑 범위와 KiB 단위 메트릭을 분리한다."""
    entries=[]
    current=None
    for line in text.splitlines():
        if HEADER.match(line):
            fields=line.split(None,5)
            if len(fields)<5: raise ValueError("invalid mapping")
            start,end=map(lambda v:int(v,16),fields[0].split("-"))
            major,minor=map(lambda v:int(v,16),fields[3].split(":"))
            current={"start":start,"end":end,"permissions":fields[1],"offset":int(fields[2],16),
                     "device":[major,minor],"inode":int(fields[4]),"path":fields[5] if len(fields)>5 else "",
                     "metrics_kib":{}}
            entries.append(current)
        elif smaps and current is not None and ":" in line:
            key,value=line.split(":",1)
            if key in METRICS:
                current["metrics_kib"][key]=int(value.split()[0])
    return entries

def candidate_name(path):
    """Candidate naming only; avoid matching unrelated words such as sample."""
    name=Path(path).name.lower()
    return name.endswith((".ple",".mmap",".safetensors",".gguf")) or bool(
        re.search(r"(^|[^a-z0-9])ple([^a-z0-9]|$)",name))

def is_candidate(entry):
    """이름 기반 후보는 PLE 확정 증거가 아니다."""
    path=entry["path"].removesuffix(" (deleted)").lower()
    return bool(entry["inode"] and candidate_name(path))

def scan_error(pid,source,exc):
    code=getattr(exc,"errno",None)
    kind="RACE_POSSIBLE" if code in (errno.ENOENT,errno.ESRCH) else ("PERMISSION" if code in (errno.EACCES,errno.EPERM) else "OTHER")
    return {"pid":str(pid),"source":source,"error":str(exc),"errno":code,"kind":kind}

def pid_start_time(path):
    """Read Linux stat field 22 without splitting the parenthesized comm."""
    raw=(path/"stat").read_text()
    end=raw.rfind(")")
    if end<0 or "(" not in raw[:end]: raise ValueError("invalid proc stat")
    fields=raw[end+1:].split()
    if len(fields)<20: raise ValueError("missing PID start time")
    value=int(fields[19])
    if value<0: raise ValueError("invalid PID start time")
    return value

def pid_set(proc):
    return sorted(int(p.name) for p in proc.iterdir() if p.name.isdecimal())

def file_identity(target):
    """Exact regular-file metadata; no filename-based equality."""
    s=Path(target).stat()
    if not stat.S_ISREG(s.st_mode): raise ValueError("regular file required")
    return [s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns]

def identity_key(identity):
    return (os.major(identity[0]),os.minor(identity[0]),identity[1])

def scan(proc=Path("/proc"), target=None, detailed=False):
    """Preserve the legacy single-target API and its safety checks."""
    identities=None if target is None else {identity_key(file_identity(target))}
    return _scan(proc,identities,detailed,target)

def scan_many(targets,proc=Path("/proc"),detailed=True):
    """Collect selected identities in one visible PID traversal; never certify absence."""
    before={}; invalid={}
    for raw in targets:
        name=str(raw)
        try: before[name]=file_identity(raw)
        except (OSError,ValueError) as exc: invalid[name]=scan_error("target","identity before",exc)
    if not before:
        return {"targets":{},"invalid":invalid,"shared_scan":None,"complete":False}
    shared=_scan(proc,{identity_key(v) for v in before.values()},detailed)
    maps_by_key={}; fds_by_key={}
    for row in shared["matches"]:
        maps_by_key.setdefault((*row["device"],row["inode"]),[]).append(row)
    for row in shared["fd_matches"]:
        fds_by_key.setdefault((*row["device"],row["inode"]),[]).append(row)
    results={}
    for name,identity in before.items():
        key=identity_key(identity)
        mapping={**shared,"target":name,"matches":maps_by_key.get(key,[]),
                 "fd_matches":fds_by_key.get(key,[])}
        mapping["observed_pss_kib"]=sum(x["metrics_kib"].get("Pss",0) for x in mapping["matches"]) if detailed else None
        after=None; error=None
        try: after=file_identity(name)
        except (OSError,ValueError) as exc: error=scan_error("target","identity after",exc)
        results[name]={"identity":identity,"identity_after":after,
                       "identity_status":"MATCHED" if after==identity else "UNVERIFIED",
                       "identity_error":error,"mapping":mapping}
    unique=len({identity_key(v) for v in before.values()})
    final=shared["pid_set_after"]
    stable=sum(row["stable"] is True for row in shared["pid_observations"])
    seen=shared["pids_seen"]
    coverage={"initial_pids":seen,"final_pids":len(final) if final is not None else None,
              "stable_pids":stable,"unstable_pids":seen-stable,
              "maps_read":shared["maps_pids_read"],"maps_not_read":seen-shared["maps_pids_read"],
              "fd_read_without_errors":shared["fd_pids_read_without_errors"],
              "fd_not_read_without_errors":seen-shared["fd_pids_read_without_errors"],
              "pids_added":len(shared["pids_added"]) if final is not None else None,
              "pids_removed":len(shared["pids_removed"]) if final is not None else None}
    return {"targets":results,"invalid":invalid,"shared_scan":{"pids_seen":seen,
            "target_count":len(before),"unique_identities":unique,
            "invalid_target_count":len(invalid),"alias_path_count":len(before)-unique,
            "pid_coverage":coverage,"error_counts":dict(shared["error_counts"]),
            "error_source_counts":dict(Counter(e["source"] for e in shared["errors"])),
            "error_event_count":len(shared["errors"]),
            "unique_identity_match_counts":{"maps":len(shared["matches"]),"fd":len(shared["fd_matches"])},
            "pid_traversals":1,"complete":False},"complete":False}

def fd_mount_id(info):
    """Optional Linux fdinfo mount identifier; never infer it from a path."""
    values=[line.split(":",1)[1].strip() for line in info.splitlines() if line.startswith("mnt_id:")]
    if not values: return None
    if len(values)!=1 or not values[0].isdecimal() or int(values[0])<=0:
        raise ValueError("invalid fdinfo mount ID")
    return int(values[0])

def _scan(proc,identities,detailed,target=None):
    """Shared scanner: collect only requested identity matches, once per PID."""
    result={"matches":[],"fd_matches":[],"errors":[],"pids_seen":0,"scope":"visible PID namespace",
            "complete":False,"target":str(target) if target else None,
            "fd_scan":"TARGET_IDENTITY_ONLY" if identities is not None else "NOT_RUN_NO_TARGET",
            "effective_uid":os.geteuid(),"maps_pids_read":0,"fd_pids_read_without_errors":0}
    initial=pid_set(proc)
    result["pid_set_before"]=initial
    result["pid_observations"]=[]
    for number in initial:
        p=proc/str(number)
        start=None
        try: start=pid_start_time(p)
        except (OSError,ValueError) as exc: result["errors"].append(scan_error(p.name,"pid stat before",exc))
        match_start=len(result["matches"])
        fd_start=len(result["fd_matches"])
        result["pids_seen"]+=1
        try:
            rows=parse_maps((p/("smaps" if detailed else "maps")).read_text(),detailed)
            result["maps_pids_read"]+=1
            for row in rows:
                if ((*row["device"],row["inode"]) in identities if identities is not None else is_candidate(row)):
                    result["matches"].append({"pid":int(p.name),**row,
                        "deleted_path_hint":row["path"].endswith(" (deleted)")})
        except (OSError,ValueError) as exc:
            result["errors"].append(scan_error(p.name,"maps/smaps",exc))
        if identities is not None:
            fd_errors=len(result["errors"])
            try:
                for fd in (p/"fd").iterdir():
                    try:
                        s=fd.stat()
                        if (os.major(s.st_dev),os.minor(s.st_dev),s.st_ino) in identities:
                            match={"pid":int(p.name),"fd":fd.name,"access":"UNKNOWN",
                                   "device":[os.major(s.st_dev),os.minor(s.st_dev)],"inode":s.st_ino,
                                   "link_count":s.st_nlink,"deleted_status":"UNVERIFIED",
                                   "mount_id":None,"mount_id_status":"UNVERIFIED"}
                            try:
                                info=(p/"fdinfo"/fd.name).read_text()
                                mount_id=fd_mount_id(info)
                                match["mount_id"]=mount_id
                                flag_line=next((x for x in info.splitlines() if x.startswith("flags:")),None)
                                if flag_line is None: raise ValueError("missing fd flags")
                                flags=int(flag_line.split()[1],8)
                                if flags & getattr(os,"O_PATH",0): match["access"]="PATH_ONLY"
                                else: match["access"]={os.O_RDONLY:"READ_ONLY",os.O_WRONLY:"WRITE_ONLY",os.O_RDWR:"READ_WRITE"}.get(flags&os.O_ACCMODE,"UNKNOWN")
                            except (OSError,ValueError,IndexError) as exc:
                                result["errors"].append(scan_error(p.name,"fdinfo",exc))
                            try:
                                current=fd.stat()
                                if (current.st_dev,current.st_ino)!=(s.st_dev,s.st_ino):
                                    raise OSError(errno.ESRCH,"FD identity changed")
                                match["identity_recheck"]="MATCHED"
                                if match["mount_id"] is not None:
                                    match["mount_id_status"]="OBSERVED"
                                match["link_count_after"]=current.st_nlink
                                if current.st_nlink==s.st_nlink:
                                    match["deleted_status"]="UNLINKED_OBSERVED" if stat.S_ISREG(s.st_mode) and s.st_nlink==0 else "NOT_OBSERVED"
                                else:
                                    result["errors"].append(scan_error(p.name,"fd link count",OSError(errno.ESRCH,"FD link count changed")))
                            except OSError as exc:
                                match["identity_recheck"]="UNVERIFIED"
                                match["access"]="UNKNOWN"
                                result["errors"].append(scan_error(p.name,"fd identity recheck",exc))
                            result["fd_matches"].append(match)
                    except OSError as exc:
                        result["errors"].append(scan_error(p.name,"fd",exc))
            except OSError as exc:
                result["errors"].append(scan_error(p.name,"fd directory",exc))
            if len(result["errors"])==fd_errors: result["fd_pids_read_without_errors"]+=1
        end=None
        try: end=pid_start_time(p)
        except (OSError,ValueError) as exc: result["errors"].append(scan_error(p.name,"pid stat after",exc))
        stable=start is not None and end is not None and start==end
        if start is not None and end is not None and start!=end:
            result["errors"].append(scan_error(p.name,"pid identity",OSError(errno.ESRCH,"PID start time changed")))
        result["pid_observations"].append({"pid":number,"start_before":start,"start_after":end,"stable":stable})
        for row in result["matches"][match_start:]+result["fd_matches"][fd_start:]:
            row["pid_identity_status"]="MATCHED" if stable else "UNVERIFIED"
            if not stable and "deleted_status" in row:
                row["deleted_status"]="UNVERIFIED"
                row["mount_id_status"]="UNVERIFIED"
                row["access"]="UNKNOWN"
            row["pid_start_time"]=start if stable else None
    try:
        final=pid_set(proc)
        result["pid_set_after"]=final
        result["pids_added"]=sorted(set(final)-set(initial))
        result["pids_removed"]=sorted(set(initial)-set(final))
        if final!=initial:
            result["errors"].append(scan_error("scope","pid set",OSError(errno.ESRCH,"visible PID set changed")))
    except OSError as exc:
        result["pid_set_after"]=None
        result["errors"].append(scan_error("scope","pid set after",exc))
    result["error_counts"]=dict(Counter(e["kind"] for e in result["errors"]))
    result["observed_pss_kib"]=sum(x["metrics_kib"].get("Pss",0) for x in result["matches"]) if detailed else None
    result["note"]="Snapshot only; no absence proof, no global PLE residency claim; shared RSS may be double-counted."
    return result

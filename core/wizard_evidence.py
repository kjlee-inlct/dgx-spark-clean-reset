"""Wizard read-only evidence collection. Never grants deletion permission."""
from collections import Counter
import datetime
import errno
import hashlib
import os
from pathlib import Path
import re
import stat
import sys
import uuid
import manager as m
import reset_plan as rp
from analyzers import storage_discovery as sd, namespace_analyzer as ns, system_analyzer as sa
from cleanup import cache_cleanup
from core import inventory
from recovery import docker_recreate

def report_dir():
    p=m.ROOT/"reports"
    p.mkdir(mode=0o700,exist_ok=True)
    if p.is_symlink() or not p.is_dir() or p.stat().st_uid!=os.getuid():
        raise ValueError("unsafe reports directory")
    return p

def save_report(label,data):
    p=report_dir()/(label+"-"+datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"-"+uuid.uuid4().hex[:8]+".json")
    rp.save(p,data)
    with p.open("rb") as f: digest=hashlib.file_digest(f,"sha256").hexdigest()
    print("Saved local report:",p,"SHA256:",digest)
    print("Reports may contain private information; do not share raw reports.")
    return p

def error_record(exc):
    return {"status":"UNVERIFIED","errno":getattr(exc,"errno",None),"error":str(exc)}

def safe_call(fn,*args):
    try: return fn(*args)
    except Exception as exc: return error_record(exc)

def selections(value,count):
    """Exact positive indexes, duplicates rejected."""
    nums=[int(x) for x in value.replace(","," ").split()]
    if not nums or len(set(nums))!=len(nums) or any(n<1 or n>count for n in nums):
        raise ValueError("invalid selection")
    return [n-1 for n in nums]

def choose(rows,label,format_row,optional=False):
    if not rows: print("No candidates"); return []
    for i,row in enumerate(rows,1): print(i,format_row(row))
    while True:
        value=input(label+" (space/comma separated, blank cancels): ").strip()
        if not value: return []
        try: return [rows[i] for i in selections(value,len(rows))]
        except ValueError: print("Invalid selection; enter listed numbers.")

def root_choices(home,docker):
    """Offer known roots and model-looking bind sources; no automatic mount traversal."""
    home=Path(home)
    choices={}
    def add(p,source):
        p=Path(p)
        if p.is_absolute():
            choices.setdefault(str(p),[]).append(source)
    for p in sd.roots(home): add(p,"default/environment")
    for p in (home/".cache/huggingface/hub",home/".cache/blazux-orcarouter/recipe-views"):
        add(p,"known AI layout")
    workspace=home/"Workspace"/"llm"
    if workspace.is_dir() and workspace.resolve()==workspace:
        for repo in sorted(workspace.iterdir()):
            if repo.is_dir() and not repo.is_symlink():
                for leaf in ("hf-cache","recipe-views"):
                    p=repo/leaf
                    if p.exists() or p.is_symlink(): add(p,"workspace AI layout")
    for c in docker.get("containers",[]):
        for mount in c.get("mounts",[]):
            source=mount.get("Source")
            if mount.get("Type")=="bind" and source and re.search(r"model|huggingface|hf-cache|recipe-views|vllm",source+" "+str(mount.get("Destination","")),re.I):
                add(source,"Docker bind: "+str(c.get("name")))
    return [{"path":p,"provenance":v,"presence":presence(Path(p))} for p,v in sorted(choices.items())]

def presence(p):
    try:
        s=p.lstat()
        return "SYMLINK" if stat.S_ISLNK(s.st_mode) else "PRESENT"
    except FileNotFoundError: return "MISSING"
    except OSError: return "UNVERIFIED"

def tree_evidence(raw,limit=100000):
    """Bounded metadata-only tree walk; no links, nested mounts or Git metadata traversal."""
    p=Path(raw)
    if not p.is_absolute() or p.resolve()!=p: raise ValueError("canonical absolute path required")
    root=p.lstat()
    if not stat.S_ISDIR(root.st_mode): raise ValueError("directory required")
    mounts=set()
    for line in Path("/proc/self/mountinfo").read_text().splitlines():
        fields=line.split()
        if len(fields)<6: raise ValueError("invalid mountinfo")
        mounts.add(Path(re.sub(r"\\([0-7]{3})",lambda x:chr(int(x.group(1),8)),fields[4])))
    errors=[]; boundaries=[]; links=[]; inodes={}; visited=0; truncated=False
    git_ancestors=[str(x) for x in (p,*p.parents) if os.path.lexists(x/".git")]
    if p in mounts: boundaries.append({"path":str(p),"kind":"ROOT_MOUNT"})
    def onerror(e): errors.append(error_record(e))
    for base,dirs,names in os.walk(p,followlinks=False,onerror=onerror):
        for name in sorted(dirs+names):
            if visited>=limit: truncated=True; break
            visited+=1; x=Path(base)/name
            try:
                s=x.lstat()
                if name==".git" or x in mounts or s.st_dev!=root.st_dev:
                    boundaries.append({"path":str(x),"kind":"GIT_OR_MOUNT"})
                    if name in dirs: dirs.remove(name)
                elif stat.S_ISLNK(s.st_mode):
                    links.append({"path":str(x),"target":os.readlink(x)})
                    if name in dirs: dirs.remove(name)
                elif stat.S_ISREG(s.st_mode):
                    key=(s.st_dev,s.st_ino)
                    row=inodes.setdefault(key,{"bytes":s.st_size,"allocated":s.st_blocks*512,"nlink":s.st_nlink,"seen":0,"path":str(x)})
                    row["seen"]+=1
                elif not stat.S_ISDIR(s.st_mode):
                    boundaries.append({"path":str(x),"kind":"SPECIAL"})
            except OSError as exc:
                errors.append(error_record(exc))
                if name in dirs: dirs.remove(name)
        if truncated: break
    shared=[r for r in inodes.values() if r["nlink"]>r["seen"]]
    return {"path":str(p),"identity":[root.st_dev,root.st_ino,root.st_mtime_ns],"visited":visited,
            "unique_regular_files":len(inodes),"logical_bytes":sum(r["bytes"] for r in inodes.values()),
            "allocated_bytes_unique":sum(r["allocated"] for r in inodes.values()),
            "outside_link_possible_bytes":sum(r["allocated"] for r in shared),
            "outside_link_candidates":shared,"symlinks":links,"boundaries":boundaries,"git_ancestors":git_ancestors,
            "errors":errors,"truncated":truncated,"authorization":"BLOCKED",
            "note":"Per-root observed blocks only, not reclaimable bytes. Overlapping roots cannot be summed. No writer fence."}

def storage_report(paths,docker,limit=10000):
    rows=[]
    for p in paths:
        tree=safe_call(tree_evidence,p)
        # Do not follow a noncanonical root even for the candidate scan.
        discovery=(safe_call(sd.scan,[Path(p)],limit) if "identity" in tree else
                   {"status":"UNVERIFIED","reason":"root validation failed"})
        rows.append({"path":str(p),"discovery":discovery,"tree":tree})
    return {"roots":rows,"docker":docker,"authorization":"BLOCKED"}

def target_report(paths):
    return {"effective_uid":os.geteuid(),"scope":"visible PID namespace",
            "targets":[{"path":str(p),"evidence":safe_call(ns.observe,p)} for p in paths],
            "authorization":"BLOCKED","complete":False}

def venv_report(home):
    home=Path(home)
    candidates=[home/".venv",home/"venv"]
    for parent in (home/".virtualenvs",home/"Workspace"/"llm"):
        if parent.is_dir() and parent.resolve()==parent:
            for p in sorted(parent.iterdir()):
                if p.is_dir() and not p.is_symlink():
                    candidates.extend([p,p/".venv",p/"venv"])
    rows=[]
    for p in sorted(set(candidates)):
        if p.resolve()==p and (p/"pyvenv.cfg").is_file() and not (p/"pyvenv.cfg").is_symlink():
            rows.append({"path":str(p),"status":"PROTECTED_REVIEW_ONLY"})
    return {"python":sys.executable,"prefix":sys.prefix,"base_prefix":sys.base_prefix,
            "active_venv":os.environ.get("VIRTUAL_ENV"),"candidates":rows,"complete":False,"authorization":"BLOCKED"}

def runtime_report(config):
    services=sa.services()
    docker=safe_call(inventory.collect_docker,config)
    ai=[]; process_errors=[]
    for p in Path("/proc").iterdir():
        if not p.name.isdecimal(): continue
        try:
            name=(p/"comm").read_text().strip()
            if re.search(r"vllm|ollama|orcarouter|blazux|python|uvicorn",name,re.I):
                ai.append({"pid":int(p.name),"comm":name,"cgroup":sa.read(p/"cgroup")})
        except OSError as exc: process_errors.append({"pid":p.name,**error_record(exc)})
    startup=[]
    home=Path.home()
    for directory in (Path("/etc/xdg/autostart"),home/".config/autostart",home/".config/systemd/user"):
        if not directory.is_dir() or directory.is_symlink(): continue
        for p in sorted(directory.iterdir()):
            startup.append({"path":str(p),"kind":"SYMLINK" if p.is_symlink() else "ENTRY",
                            "status":"REVIEW_ONLY"})
    return {"services":services,"docker":docker,"process_candidates":ai,"process_errors":process_errors,
            "startup_candidates":startup,"complete":False,
            "authorization":"BLOCKED","note":"Process names/cgroups and startup paths are candidates, not ownership proof; no command lines or environments collected."}

def docker_review(config,kind,targets):
    inv=inventory.collect_docker(config)
    resources={(r["kind"],r["target"]):r for r in inv.get("resources",[])}
    rows=[]
    for target in targets:
        row=resources.get((kind,target))
        if not row: rows.append({"target":target,"status":"UNVERIFIED"}); continue
        rows.append({"inventory":row,"recovery":safe_call(docker_recreate.inspect,kind,target)})
    return {"status":inv["status"],"daemon":inv["daemon"],"targets":rows,"authorization":"BLOCKED"}

def backup_choices():
    p=m.ROOT/"backups"
    if not p.is_dir() or p.is_symlink(): return []
    return [x for x in sorted(p.iterdir()) if x.is_dir() and not x.is_symlink()]

def backup_review(path):
    from backup.data_backup import verify
    from core.engine import backup_digest
    p=Path(path)
    return {"path":str(p),"data":safe_call(verify,p),"settings":safe_call(backup_digest,p),
            "authorization":"BLOCKED","note":"Manual inspect/log backup is not complete recovery evidence."}

def previous_targets(doc):
    """Only paths are reused; observations themselves are never used as fresh proof."""
    if doc.get("authorization")!="BLOCKED" or not isinstance(doc.get("targets"),list):
        raise ValueError("select a menu 09 namespace report")
    paths=[]
    for row in doc["targets"]:
        p=row.get("path")
        if not isinstance(p,str) or not Path(p).is_absolute(): raise ValueError("invalid target path")
        if p not in paths: paths.append(p)
    return paths

def mode_report(mode,data,previous=None):
    data=dict(data)
    data["review_mode"]=mode
    data["authorization"]="BLOCKED"
    data["execution_plan"]=False
    if mode=="ple-only" and previous is not None:
        data["target_observations"]=target_report(previous_targets(previous))
        data["evidence_reuse"]="PATHS_ONLY_FRESH_OBSERVATION"
    if mode=="keep-models":
        data["preservation"]={"host_model_paths":"KEEP","container_layers_and_images":"KEEP_PENDING_PROVENANCE",
            "volumes":"KEEP","networks":"NO_DELETE_AUTHORIZATION"}
    return data

def intent_review(mode,rows,paths,disposition,config):
    if disposition not in ("recover","discard"): raise ValueError("invalid disposition")
    return {"review_schema":1,"kind":"CLEANUP_INTENT_REVIEW","mode":mode,
            "disposition":disposition,"docker_targets":rows,"host_targets":paths,"policy":config,
            "recovery":"UNVERIFIED","authorization":"BLOCKED","execution_plan":False,
            "note":"Intent only. Discard is not approval, does not relax protection, and cannot be passed as a wizard execution plan."}

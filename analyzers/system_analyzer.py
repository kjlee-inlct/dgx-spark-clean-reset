"""메모리, 마운트, 커널 및 서비스 증거 수집."""
import json
from pathlib import Path
import re
import manager as m

def command(args):
    try: return {"status":"OBSERVED","value":m.run(args,True).stdout}
    except Exception as exc: return {"status":"UNVERIFIED","error":str(exc)}

def read(path):
    try: return {"status":"OBSERVED","value":Path(path).read_text()}
    except OSError as exc: return {"status":"UNVERIFIED","error":str(exc)}

def memory():
    return {"meminfo":read("/proc/meminfo"),"swaps":read("/proc/swaps"),
            "zram":command(["zramctl","--output-all"]),"gpu":command(["nvidia-smi","-q"]),
            "mountinfo":read("/proc/self/mountinfo"),
            "mounts":command(["findmnt","--json","-o","TARGET,SOURCE,FSTYPE,OPTIONS"]),
            "disks":command(["lsblk","--json","-o","NAME,SIZE,FSTYPE,MOUNTPOINTS"])}

def kernel():
    keys=["vm.nr_hugepages","vm.swappiness","vm.overcommit_memory","vm.max_map_count","vm.min_free_kbytes"]
    return {"cmdline":read("/proc/cmdline"),"sysctl":{k:read("/proc/sys/"+k.replace(".","/")) for k in keys},
            "thp":read("/sys/kernel/mm/transparent_hugepage/enabled"),
            "hugepage_dirs":sorted(str(p) for p in Path("/sys/kernel/mm/hugepages").glob("*")),
            "fstab":read("/etc/fstab")}

def classify(name):
    if re.match(r"^(open-webui|portainer|ufw|dbus|cron|nvsm|xrdp|gnome-remote-desktop)([-@.]|$)",name,re.I):
        return "PROTECTED_CANDIDATE"
    if re.match(r"^(ollama|vllm|orcarouter|blazux)([-@.]|$)",name,re.I):
        return "AI_CANDIDATE"
    if re.match(r"^(nvidia|nv-|dgx|docker|containerd|ssh|networkmanager|systemd)",name,re.I):
        return "PROTECTED_CANDIDATE"
    return "UNKNOWN"

def services():
    out={}
    for scope in ("system","user"):
        args=["systemctl"]+(["--user"] if scope=="user" else [])
        result=command(args+["list-unit-files","--type=service","--no-legend","--no-pager"])
        if result["status"]=="OBSERVED":
            result["candidates"]=[{"unit":line.split()[0],"class":classify(line.split()[0]),"unit_file_state":line.split()[1] if len(line.split())>1 else "UNKNOWN"}
                for line in result["value"].splitlines() if line.split() and line.split()[0].endswith(".service")]
        out[scope]={"units":result,"running":command(args+["list-units","--type=service","--state=running","--no-pager"]),
                    "timers":command(args+["list-timers","--all","--no-pager"])}
    return out

UNIT_PROPERTIES=("Id","LoadState","ActiveState","SubState","UnitFileState","MainPID","ControlGroup","FragmentPath","DropInPaths")

def unit_details(unit,scope):
    """Only fixed non-secret systemd properties; no ExecStart or environment."""
    if scope not in ("system","user") or not re.fullmatch(r"[A-Za-z0-9_.@:\\-]+[.]service",unit) or unit.startswith("-"):
        raise ValueError("invalid service selection")
    args=["systemctl"]+(["--user"] if scope=="user" else [])
    result=command(args+["show","--no-pager",*(f"--property={k}" for k in UNIT_PROPERTIES),"--",unit])
    if result["status"]!="OBSERVED": return result
    fields={}
    for line in result["value"].splitlines():
        key,sep,val=line.partition("=")
        if sep and key in UNIT_PROPERTIES: fields[key]=val
    if fields.get("Id")!=unit:
        return {"status":"UNVERIFIED","error":"unit identity mismatch","properties":fields}
    return {"status":"OBSERVED","properties":fields}

def docker():
    """환경 변수/비밀값 대신 명시적인 이미지 및 mount 의존성만 저장."""
    try: ids=m.run(m.DOCKER+["ps","-aq","--no-trunc"],True).stdout.split()
    except Exception as exc: return {"status":"UNVERIFIED","error":str(exc)}
    out={"status":"OBSERVED","containers":[],"errors":[]}
    for target in ids:
        try:
            d=json.loads(m.run(m.DOCKER+["container","inspect",target],True).stdout)[0]
            out["containers"].append({"id":d.get("Id"),"name":d.get("Name"),"image":d.get("Image"),
                "running":d.get("State",{}).get("Running"),"mounts":d.get("Mounts",[]),
                "restart":d.get("HostConfig",{}).get("RestartPolicy")})
        except Exception as exc: out["errors"].append({"id":target,"error":str(exc)})
    if out["errors"]: out["status"]="PARTIAL"
    return out

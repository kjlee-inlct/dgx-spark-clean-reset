"""설정은 JSON 데이터만 허용하며 기본 보호 정책을 완화할 수 없다."""
import json
import re
from pathlib import Path

MODES=("custom","docker-only","ple-only","keep-models","full")
PROTECTED=re.compile(r"(^|[/_.:-])(nvidia|dgx|nvcr|containerd|systemd|ssh|networkmanager|docker|dashboard|portainer|open[-_]webui)([/_.:-]|$)",re.I)
DEFAULT={"schema":1,"protected_targets":[]}

def load_config(path=None):
    data=json.loads(Path(path).read_text()) if path else dict(DEFAULT)
    if not isinstance(data,dict) or set(data)!=set(DEFAULT) or type(data["schema"]) is not int or data["schema"]!=1:
        raise ValueError("invalid configuration schema")
    if not isinstance(data["protected_targets"],list) or not all(isinstance(x,str) and x for x in data["protected_targets"]):
        raise ValueError("invalid protected_targets")
    return data

def protect(kind,target,details,config):
    if target in config["protected_targets"]: return "PROTECTED"
    if kind=="network" and details.get("Name") in ("bridge","host","none"): return "PROTECTED"
    labels=details.get("Labels") or details.get("Config",{}).get("Labels") or {}
    names=[target,details.get("Name") or "",details.get("Config",{}).get("Image") or ""]
    names.extend(details.get("RepoTags") or [])
    names.extend(str(k) for k in labels)
    names.extend(str(v) for v in labels.values())
    if any(PROTECTED.search(n) for n in names): return "PROTECTED"
    return "REVIEW_REQUIRED"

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

def protection_reasons(kind,target,details,config):
    """Expose rule provenance without disclosing label or environment values."""
    reasons=[]
    if target in config["protected_targets"]: reasons.append({"rule":"EXACT_TARGET"})
    if kind=="network" and details.get("Name") in ("bridge","host","none"):
        reasons.append({"rule":"DEFAULT_NETWORK"})
    cfg=details.get("Config") or {}
    labels=details.get("Labels") or cfg.get("Labels") or {}
    names=[("target",target),("name",details.get("Name") or ""),("config_image",cfg.get("Image") or "")]
    names.extend(("repo_tag",x) for x in details.get("RepoTags") or [])
    names.extend(("label_key",str(k)) for k in labels)
    names.extend(("label_value",str(v)) for v in labels.values())
    for source,value in names:
        match=PROTECTED.search(value)
        if match:
            row={"rule":"DEFAULT_PATTERN","source":source,"token":match.group(2).lower()}
            if row not in reasons: reasons.append(row)
    return reasons

def protect(kind,target,details,config):
    return "PROTECTED" if protection_reasons(kind,target,details,config) else "REVIEW_REQUIRED"

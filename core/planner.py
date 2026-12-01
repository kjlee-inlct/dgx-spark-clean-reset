"""명시적 대상만 선택하고 보호 및 의존성 검사를 통과한 Docker 계획을 만든다."""
from core.policy import MODES
from core.inventory import collect_docker
import reset_plan as rp

def check_selection(inv,targets,mode):
    if mode not in MODES: raise ValueError("invalid mode")
    if inv.get("status")!="OBSERVED": raise ValueError("incomplete Docker inventory")
    if not targets or len(set(targets))!=len(targets): raise ValueError("empty or duplicate selection")
    if mode=="ple-only": raise ValueError("PLE execution blocked: global mapping evidence unavailable")
    # Keep-models is conservative: container layers and images can contain models.
    if mode=="keep-models" and any(k!="network" for k,t in targets):
        raise ValueError("keep-models permits only detached networks until model storage provenance is known")
    resources={(x["kind"],x["target"]):x for x in inv["resources"]}
    selected=set(targets)
    for key in selected:
        item=resources.get(key)
        if not item or item["class"]!="REVIEW_REQUIRED": raise ValueError("protected or unknown target: "+str(key))
        if item["kind"]=="container" and (item.get("running") is not False or item.get("restarting")):
            raise ValueError("stop container first")
        if item["kind"]=="network" and item.get("attached"): raise ValueError("attached network")
    for item in inv["resources"]:
        if item["kind"]!="container": continue
        c=("container",item["target"])
        if c in selected: continue
        if ("image",item.get("image")) in selected: raise ValueError("image used by retained container")
        for mount in item.get("mounts",[]):
            if mount.get("Type")=="volume" and ("volume",mount.get("Name")) in selected:
                raise ValueError("volume used by retained container")
    return True

def build(mode,targets,config):
    inv=collect_docker(config)
    check_selection(inv,targets,mode)
    docker=rp.make_plan(targets,mode=="keep-models")
    if docker["daemon"]!=inv["daemon"]: raise ValueError("daemon changed")
    return {"schema":1,"mode":mode,"policy":config,"docker":docker,
            "scope":"selected Docker resources only",
            "manual_pending":["system/user service review","PLE global mappings","host model/cache cleanup",
                              "kernel settings recovery","operator reboot","DGX hardware acceptance"]}

def validate(plan,config,remaining=None):
    if plan.get("schema")!=1 or plan.get("policy")!=config or plan.get("mode") not in MODES:
        raise ValueError("plan schema or policy changed")
    docker=plan["docker"]
    if not docker["items"]: raise ValueError("empty plan")
    items=docker["items"] if remaining is None else remaining
    targets=[(x["kind"],x["target"]) for x in items]
    inv=collect_docker(config)
    if inv["daemon"]!=docker["daemon"]: raise ValueError("daemon drift")
    if inv.get("status")!="OBSERVED": raise ValueError("incomplete Docker inventory")
    if targets: check_selection(inv,targets,plan["mode"])
    for item in items:
        if rp.inspect(item["kind"],item["target"])!=item: raise ValueError("target drift")
    return inv

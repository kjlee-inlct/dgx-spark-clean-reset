"""실시간 Docker inventory; 조회 실패는 삭제 가능 판정으로 변환하지 않는다."""
import json
import manager as m
import reset_plan as rp
from analyzers import system_analyzer as sa,ple_analyzer
from cleanup.cache_cleanup import candidates
from core.policy import protect,protection_reasons

def details(kind,target):
    m.docker_command(kind,target)
    result=json.loads(m.run(m.DOCKER+[kind,"inspect",target],True).stdout)
    if len(result)!=1: raise ValueError("ambiguous inspect")
    return result[0]

def collect_docker(config):
    daemon=rp.daemon_identity()
    if not daemon: raise ValueError("Docker daemon identity unavailable")
    result={"daemon":daemon,"resources":[],"errors":[]}
    for kind,cmd in rp.LISTS.items():
        try: targets=sorted(set(m.run(m.DOCKER+cmd,True).stdout.split()))
        except Exception as exc:
            result["errors"].append({"kind":kind,"error":str(exc)}); continue
        for target in targets:
            try:
                d=details(kind,target)
                if kind!="volume" and d.get("Id")!=target: raise ValueError("inspect identity mismatch")
                if kind=="volume" and d.get("Name")!=target: raise ValueError("inspect identity mismatch")
                item={"kind":kind,"target":target,"name":d.get("Name"),"class":protect(kind,target,d,config),
                      "protection_reasons":protection_reasons(kind,target,d,config),
                      "identity":rp.digest({k:d.get(k) for k in
                         ("Id","Name","Created","CreatedAt","Config","HostConfig","Labels","Options","Driver","Mounts","RepoTags")})}
                if kind=="image": item["tags"]=d.get("RepoTags") or []
                if kind=="container":
                    item.update(image=d.get("Image"),mounts=d.get("Mounts",[]),
                                pid=d.get("State",{}).get("Pid"),
                                restart=d.get("HostConfig",{}).get("RestartPolicy"),
                                running=d.get("State",{}).get("Running"),
                                restarting=d.get("State",{}).get("Restarting"),
                                networks=sorted((d.get("NetworkSettings",{}).get("Networks") or {}).keys()))
                if kind=="network": item["attached"]=sorted((d.get("Containers") or {}).keys())
                result["resources"].append(item)
            except Exception as exc: result["errors"].append({"kind":kind,"target":target,"error":str(exc)})
    # Preserve dependencies of already protected containers, including untagged images.
    protected=[x for x in result["resources"] if x["kind"]=="container" and x["class"]=="PROTECTED"]
    for item in result["resources"]:
        for c in protected:
            if (item["kind"]=="image" and item["target"]==c.get("image") or
                item["kind"]=="volume" and any(mt.get("Type")=="volume" and mt.get("Name")==item["target"] for mt in c.get("mounts",[])) or
                item["kind"]=="network" and item.get("name") in c.get("networks",[])):
                item["class"]="PROTECTED"
                item["protection_reasons"].append({"rule":"PROTECTED_CONTAINER_DEPENDENCY","container":c["target"]})
    if rp.daemon_identity()!=daemon: raise ValueError("daemon changed during inventory")
    result["status"]="UNVERIFIED" if result["errors"] else "OBSERVED"
    return result

def collect(config):
    result={}
    for key,fn in {"docker":lambda:collect_docker(config),"memory":sa.memory,"kernel":sa.kernel,
                   "services":sa.services,"ple":ple_analyzer.scan,"cache":candidates}.items():
        try: result[key]=fn()
        except Exception as exc: result[key]={"status":"UNVERIFIED","error":str(exc)}
    return result

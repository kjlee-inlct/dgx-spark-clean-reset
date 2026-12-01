"""제한된 독립 local bridge 네트워크 복구 시험. 원본 삭제/수정 없음."""
import argparse
import ipaddress
import json
import sys
import uuid
import manager as m
import reset_plan as rp
from backup.data_backup import private_dir,artifact,verify,entry
from core.policy import protect,load_config

def spec(d):
    if d.get("Driver")!="bridge" or d.get("Scope")!="local" or d.get("Containers") or d.get("Options") or d.get("EnableIPv6") or d.get("Ingress") or d.get("ConfigOnly") or d.get("ConfigFrom",{}).get("Network"):
        raise ValueError("unsupported or attached network")
    if d.get("Name") in ("bridge","host","none"): raise ValueError("default network")
    ipam=d.get("IPAM") or {}
    if ipam.get("Driver")!="default" or ipam.get("Options"): raise ValueError("custom IPAM")
    configs=ipam.get("Config") or []
    if len(configs)!=1 or set(configs[0])-{"Subnet","Gateway"}: raise ValueError("unsupported IPAM config")
    subnet=ipaddress.IPv4Network(configs[0]["Subnet"])
    gateway=ipaddress.IPv4Address(configs[0]["Gateway"])
    if gateway not in subnet: raise ValueError("gateway outside subnet")
    if d.get("Labels"): raise ValueError("label/compose ownership requires manual recovery")
    return {"subnet":str(subnet),"gateway":str(gateway),"internal":bool(d.get("Internal")),"attachable":bool(d.get("Attachable"))}

def inspect(target):
    m.docker_command("network",target)
    rows=json.loads(m.run(m.DOCKER+["network","inspect",target],True).stdout)
    if len(rows)!=1 or rows[0].get("Id")!=target: raise ValueError("identity mismatch")
    return rows[0]

def capture(target,output):
    daemon=rp.daemon_identity()
    if not daemon: raise ValueError("daemon identity unavailable")
    d=inspect(target)
    if protect("network",target,d,load_config())!="REVIEW_REQUIRED": raise ValueError("protected network")
    config=spec(d)
    if rp.daemon_identity()!=daemon or inspect(target)!=d: raise ValueError("source drift")
    out=private_dir(output,True); p=out/"network.json"; rp.save(p,d)
    rp.save(out/"manifest.json",{"schema":1,"daemon":daemon,"network":target,"spec":config,
            "entries":[entry(p,coverage="METADATA_ONLY")]})

def trial(directory,output,apply=False):
    d=private_dir(directory); manifest=verify(d)
    rows=manifest["entries"]
    if len(rows)!=1 or rows[0]["coverage"]!="METADATA_ONLY": raise ValueError("invalid network backup")
    original=rp.load(artifact(d,rows[0]["file"]))
    config=spec(original)
    if original.get("Id")!=manifest["network"] or config!=manifest["spec"]: raise ValueError("backup mismatch")
    daemon=rp.daemon_identity()
    if not daemon or not manifest.get("daemon") or daemon==manifest["daemon"]: raise ValueError("separate test daemon required")
    # A disposable daemon must contain only default networks and no workloads.
    def empty():
        for k in ("container","image","volume"):
            if m.run(m.DOCKER+rp.LISTS[k],True).stdout.strip(): raise ValueError("test daemon not empty")
        for nid in m.run(m.DOCKER+rp.LISTS["network"],True).stdout.split():
            if inspect(nid).get("Name") not in ("bridge","host","none"): raise ValueError("custom network exists")
    empty()
    name="clean-reset-network-"+uuid.uuid4().hex
    args=m.DOCKER+["network","create","--driver","bridge","--subnet",config["subnet"],"--gateway",config["gateway"]]
    if config["internal"]: args.append("--internal")
    if config["attachable"]: args.append("--attachable")
    args.append(name)
    print("PLAN create trial network",name,config)
    if not apply: return
    if not m.approve("Disposable separate daemon; create "+name): raise ValueError("cancelled")
    if rp.daemon_identity()!=daemon or verify(d)!=manifest: raise ValueError("drift")
    empty()
    target=m.run(args,True).stdout.strip()
    restored=inspect(target)
    if rp.daemon_identity()!=daemon or restored.get("Name")!=name or spec(restored)!=config: raise ValueError("trial mismatch")
    rp.save(output,{"schema":1,"status":"OBSERVED_NETWORK_RECREATE","source_daemon":manifest["daemon"],"test_daemon":daemon,
                   "manifest_sha256":rp.digest(manifest),"trial_id":target,"spec":config})
    print("Trial retained; no original deletion authorization.")

def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest="action",required=True)
    a=sub.add_parser("capture"); a.add_argument("target"); a.add_argument("output")
    a=sub.add_parser("trial"); a.add_argument("directory"); a.add_argument("output"); a.add_argument("--apply",action="store_true")
    a=p.parse_args()
    try:
        if a.action=="capture": capture(a.target,a.output)
        else: trial(a.directory,a.output,a.apply)
        return 0
    except Exception as e: print("BLOCKED:",e,file=sys.stderr); return 2
if __name__=="__main__": sys.exit(main())

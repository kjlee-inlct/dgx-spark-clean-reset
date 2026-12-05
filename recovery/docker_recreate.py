"""정지 컨테이너/네트워크의 복구 가능성 조사. 임의 inspect를 실행 명령으로 변환하지 않는다."""
import argparse
import json
import sys
import manager as m
import reset_plan as rp

def container_contract(d):
    c=d.get("Config") or {}; h=d.get("HostConfig") or {}
    blockers=[]
    if d.get("State",{}).get("Running") is not False: blockers.append("not stopped")
    if d.get("Mounts") or h.get("Binds") or h.get("Mounts") or c.get("Volumes"): blockers.append("mount data")
    if h.get("Privileged") or h.get("Devices") or h.get("DeviceRequests") or h.get("CapAdd"): blockers.append("privileged/device configuration")
    if h.get("PortBindings") or h.get("PublishAllPorts"): blockers.append("published ports")
    if h.get("NetworkMode") not in ("none",): blockers.append("network dependency")
    if c.get("Env"): blockers.append("environment review")
    if h.get("RestartPolicy",{}).get("Name") not in ("","no",None): blockers.append("restart policy")
    if not d.get("Image"): blockers.append("image identity missing")
    return {"kind":"container","id":d.get("Id"),"image":d.get("Image"),"blockers":blockers,
            "status":"REVIEW_REQUIRED" if not blockers else "BLOCKED",
            "note":"Rootfs export is not full recreation; no automatic create/start."}

def network_contract(d):
    blockers=[]
    if d.get("Name") in ("bridge","host","none"): blockers.append("default network protected")
    if d.get("Containers"): blockers.append("attached container dependency")
    if d.get("Driver")!="bridge" or d.get("Scope")!="local": blockers.append("non-local bridge")
    if d.get("Ingress") or d.get("ConfigOnly") or d.get("Options") or d.get("EnableIPv6"): blockers.append("custom network configuration")
    return {"kind":"network","id":d.get("Id"),"name":d.get("Name"),"blockers":blockers,
            "status":"REVIEW_REQUIRED" if not blockers else "BLOCKED",
            "note":"IPAM, labels and network dependencies require manual reconstruction; no automatic create."}

def inspect(kind,target):
    m.docker_command(kind,target)
    rows=json.loads(m.run(m.DOCKER+[kind,"inspect",target],True).stdout)
    if len(rows)!=1 or rows[0].get("Id")!=target: raise ValueError("ambiguous or mismatched target")
    return (container_contract if kind=="container" else network_contract)(rows[0])

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("kind",choices=["container","network"]); p.add_argument("target"); p.add_argument("--output")
    a=p.parse_args()
    try:
        data=inspect(a.kind,a.target)
        if a.output: rp.save(a.output,data)
        else: print(json.dumps(data,indent=2))
        return 0
    except Exception as exc: print("BLOCKED:",exc,file=sys.stderr); return 2
if __name__=="__main__": sys.exit(main())

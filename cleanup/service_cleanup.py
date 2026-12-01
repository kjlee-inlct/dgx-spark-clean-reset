"""AI 서비스 상태/정의 확인 및 제한된 stop/disable, 이전 상태 복구."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import manager as m
from core.host_policy import AI_UNIT
from reset_plan import save,load

def observe(scope,unit):
    if scope not in ("user","system") or not AI_UNIT.fullmatch(unit): raise ValueError("unsupported unit")
    cmd=["systemctl"]+(["--user"] if scope=="user" else [])
    keys=["Id","LoadState","FragmentPath","UnitFileState","ActiveState","DropInPaths","Names"]
    text=m.run(cmd+["show",unit,*sum((["-p",k] for k in keys),[])],True).stdout
    data=dict(line.split("=",1) for line in text.splitlines() if "=" in line)
    if data.get("Id")!=unit or data.get("LoadState")!="loaded" or data.get("DropInPaths"):
        raise ValueError("alias, unknown or drop-in unit")
    if set(data.get("Names","").split())!={unit}: raise ValueError("alias unit")
    path=Path(data["FragmentPath"])
    parent=Path.home()/".config/systemd/user" if scope=="user" else Path("/etc/systemd/system")
    if path.parent!=parent or path.name!=unit or path.resolve()!=path or not path.is_file():
        raise ValueError("only direct locally installed unit definitions")
    if data.get("UnitFileState") not in ("enabled","disabled") or data.get("ActiveState") not in ("active","inactive"):
        raise ValueError("unsupported unit state")
    data["definition_sha256"]=hashlib.sha256(path.read_bytes()).hexdigest()
    return {"scope":scope,"unit":unit,"state":data}

def change(record,restore=False,apply=False):
    scope,unit=record["scope"],record["unit"]
    now=observe(scope,unit)
    old=record["state"]
    for key in ("Id","FragmentPath","definition_sha256","Names","DropInPaths"):
        if now["state"].get(key)!=old.get(key): raise ValueError("unit definition changed")
    if not restore and now!=record: raise ValueError("service state changed")
    if restore and (now["state"]["ActiveState"]!="inactive" or now["state"]["UnitFileState"]!="disabled"):
        raise ValueError("restore requires inactive disabled service")
    cmd=["systemctl"]+(["--user"] if scope=="user" else [])
    actions=[["stop",unit],["disable",unit]] if not restore else (
        [["enable",unit]] if old["UnitFileState"]=="enabled" else [])+(
        [["start",unit]] if old["ActiveState"]=="active" else [])
    print("PLAN",scope,unit,actions)
    if not apply: return
    if scope=="system":
        raise ValueError("system service changes require manual administrator review; automatic apply blocked")
    if not m.approve("Review dependencies and backup; "+str(actions)): raise ValueError("cancelled")
    if observe(scope,unit)!=now: raise ValueError("state drift")
    m.log("service_change_intent",record=record,restore=restore)
    for action in actions: m.run(cmd+action)
    final=observe(scope,unit)["state"]
    expected=(old["ActiveState"],old["UnitFileState"]) if restore else ("inactive","disabled")
    if (final["ActiveState"],final["UnitFileState"])!=expected: raise ValueError("service postcondition failed")
    m.log("service_change_done",unit=unit,restore=restore)

def main():
    p=argparse.ArgumentParser(description=__doc__); sub=p.add_subparsers(dest="action",required=True)
    a=sub.add_parser("capture"); a.add_argument("scope",choices=["user","system"]); a.add_argument("unit"); a.add_argument("output")
    for name in ("stop","restore"):
        a=sub.add_parser(name); a.add_argument("record"); a.add_argument("--apply",action="store_true")
    a=p.parse_args()
    try:
        if a.action=="capture": save(a.output,observe(a.scope,a.unit))
        else: change(load(a.record),a.action=="restore",a.apply)
        return 0
    except Exception as exc: print("BLOCKED:",exc,file=sys.stderr); return 2

if __name__=="__main__": sys.exit(main())

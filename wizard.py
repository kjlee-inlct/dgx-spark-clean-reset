#!/usr/bin/env python3
"""DGX Spark Clean Reset Wizard v0.9.6 — 명시적 선택 및 검토."""
import argparse
import json
import sys
from pathlib import Path
from core import inventory,planner,engine,session,workbench,wizard_evidence
from core.policy import load_config,MODES
import reset_plan as rp

def interactive(config):
    print("DGX Spark Clean Reset Wizard | DRY-RUN")
    print("Modes:",", ".join(MODES))
    mode=input("Mode: ").strip()
    if mode not in MODES: raise ValueError("invalid mode")
    if mode=="ple-only":
        print(json.dumps(inventory.collect(config)["ple"],indent=2))
        print("PLE cleanup BLOCKED pending global evidence"); return
    inv=inventory.collect_docker(config)
    if inv["status"]!="OBSERVED": raise ValueError("inventory incomplete")
    resources=inv["resources"]
    for i,x in enumerate(resources,1):
        print(i,x["kind"],x["target"],x.get("name"),x["class"])
    nums=[int(x) for x in input("Select resource numbers (space separated, blank cancels): ").split()]
    if not nums: return
    if any(n<1 or n>len(resources) for n in nums): raise ValueError("invalid selection")
    targets=[(resources[n-1]["kind"],resources[n-1]["target"]) for n in nums]
    plan=planner.build(mode,targets,config)
    print(json.dumps(plan,indent=2))
    output=input("Save plan path (blank cancels): ").strip()
    if output: rp.save(output,plan)
    print("Apply only through execute --apply after separate backup review.")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--config")
    sub=p.add_subparsers(dest="action")
    a=sub.add_parser("inventory"); a.add_argument("output")
    a=sub.add_parser("review"); a.add_argument("output")
    a=sub.add_parser("gate"); a.add_argument("plan"); a.add_argument("--backup"); a.add_argument("--data-backup")
    a=sub.add_parser("plan"); a.add_argument("output"); a.add_argument("--mode",choices=MODES,default="custom"); a.add_argument("--target",nargs=2,action="append",required=True)
    a=sub.add_parser("execute"); a.add_argument("plan"); a.add_argument("--session",required=True); a.add_argument("--backup"); a.add_argument("--data-backup"); a.add_argument("--apply",action="store_true"); a.add_argument("--resume",action="store_true")
    a=sub.add_parser("status"); a.add_argument("session")
    a=sub.add_parser("namespace-observe"); a.add_argument("targets",nargs="+")
    a=p.parse_args()
    try:
        config=load_config(a.config)
        if a.action=="namespace-observe":
            if any(not Path(x).is_absolute() for x in a.targets): raise ValueError("absolute paths required")
            workbench.show(wizard_evidence.target_report(a.targets))
        elif a.action=="inventory": rp.save(a.output,inventory.collect(config))
        elif a.action=="review": rp.save(a.output,workbench.review(config))
        elif a.action=="gate": workbench.show(workbench.plan_review(rp.load(a.plan),config,a.backup,a.data_backup))
        elif a.action=="plan": rp.save(a.output,planner.build(a.mode,[tuple(x) for x in a.target],config))
        elif a.action=="execute": engine.run_plan(rp.load(a.plan),config,a.session,a.backup,a.apply,a.resume,a.data_backup)
        elif a.action=="status": print(json.dumps(session.history(Path(a.session)),indent=2))
        else: workbench.menu(config)
        return 0
    except (Exception,KeyboardInterrupt) as exc:
        print("BLOCKED:",exc,file=sys.stderr); return 2

if __name__=="__main__": sys.exit(main())

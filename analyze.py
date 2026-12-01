#!/usr/bin/env python3
"""DGX 조사 CLI: 변경 작업 없음."""
import argparse
import json
from pathlib import Path
from analyzers import ple_analyzer,system_analyzer
from reset_plan import save

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("section",choices=["all","ple","memory","kernel","services","docker"])
    p.add_argument("--target",type=Path)
    p.add_argument("--detailed",action="store_true")
    p.add_argument("--output")
    a=p.parse_args()
    functions={"ple":lambda:ple_analyzer.scan(target=a.target,detailed=a.detailed),
               "memory":system_analyzer.memory,"kernel":system_analyzer.kernel,
               "services":system_analyzer.services,"docker":system_analyzer.docker}
    data={}
    for key,fn in functions.items():
        if a.section not in ("all",key): continue
        try: data[key]=fn()
        except Exception as exc: data[key]={"status":"UNVERIFIED","error":str(exc)}
    if a.output: save(a.output,data)
    else: print(json.dumps(data,indent=2,ensure_ascii=False))
    return 0

if __name__=="__main__": raise SystemExit(main())

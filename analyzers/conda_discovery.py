"""Conda 환경 목록 조사만 수행. 환경 삭제 및 base 변경 금지."""
import argparse
import json
import os
from pathlib import Path
import sys
import manager as m
import reset_plan as rp

def discover():
    try:
        data=json.loads(m.run(["conda","info","--json"],True).stdout)
    except FileNotFoundError as exc:
        if exc.filename!="conda": raise
        return {"status":"NOT_AVAILABLE","environments":[],"authorization":"BLOCKED",
                "note":"Conda executable not found on PATH; Python/venv not assessed. No environment changes."}
    base=data.get("root_prefix"); active=data.get("active_prefix")
    return {"status":"OBSERVED","environments":[{"path":p,"status":"PROTECTED" if p in (base,active) else "REVIEW_REQUIRED",
            "metadata_present":(Path(p)/"conda-meta/history").is_file()} for p in data.get("envs",[])],
            "authorization":"BLOCKED","note":"No environment changes."}

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("--output"); a=p.parse_args()
    try:
        data=discover()
        if a.output: rp.save(a.output,data)
        else: print(json.dumps(data,indent=2))
        return 0
    except Exception as e: print("BLOCKED:",e,file=sys.stderr); return 2
if __name__=="__main__": sys.exit(main())

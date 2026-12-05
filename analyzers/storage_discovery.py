"""명시적 경로와 알려진 모델 저장소 조사. 삭제 판단에는 사용하지 않는다."""
import argparse
import json
import os
from pathlib import Path
import stat
import re
from analyzers import ple_analyzer
from analyzers.system_analyzer import docker
from reset_plan import save

def roots(home):
    return [home/".cache/huggingface",home/".ollama/models",home/".cache/vllm",
            Path("/usr/share/ollama/.ollama/models"),Path("/var/lib/ollama"),
            *[Path(os.environ[k]) for k in ("HF_HOME","HF_HUB_CACHE","OLLAMA_MODELS","VLLM_CACHE_ROOT") if os.environ.get(k)]]

def file_kind(path):
    """Classify discovery candidates, not deletion permissions."""
    parts=path.parts
    if ".vllm_cache" in parts or any(
            parts[i:i+2]==(".cache","vllm") for i in range(len(parts)-1)):
        return "CACHE_CANDIDATE"
    if (path.parent.name=="blobs" and path.parent.parent.name.startswith("models--")
            and re.fullmatch(r"[0-9a-f]{40}|[0-9a-f]{64}",path.name)):
        return "FILE_CANDIDATE"
    if ple_analyzer.candidate_name(path) or path.suffix.lower()==".bin":
        return "FILE_CANDIDATE"
    return None

def scan(paths,limit=10000,excluded=()):
    found=[]; errors=[]; visited=0; truncated=False
    excluded=set(map(str,excluded))
    for raw in paths:
        p=Path(raw)
        try:
            if not p.is_absolute(): raise ValueError("absolute path required")
            s=p.lstat()
            found.append({"root":str(p),"kind":"ROOT_CANDIDATE","device":s.st_dev,"inode":s.st_ino})
            if p.is_symlink(): raise ValueError("root link not followed")
            def onerror(e): errors.append(str(e))
            for base,dirs,names in os.walk(p,followlinks=False,onerror=onerror):
                dirs[:]=sorted(x for x in dirs if x!=".git")
                for name in sorted(dirs+names):
                    visited+=1
                    if visited>limit: truncated=True; break
                    x=Path(base)/name
                    try:
                        if str(x) in excluded: continue
                        st=x.lstat()
                        if x.is_symlink():
                            found.append({"path":str(x),"kind":"LINK","target":os.readlink(x)})
                        elif stat.S_ISREG(st.st_mode) and (kind:=file_kind(x)):
                            found.append({"path":str(x),"kind":kind,"bytes":st.st_size,
                                "allocated_bytes":st.st_blocks*512,"device":st.st_dev,"inode":st.st_ino})
                    except OSError as exc: errors.append(str(exc))
                if truncated: break
                dirs[:]=[x for x in dirs if not (Path(base)/x).is_symlink() and not (Path(base)/x).is_mount() and str(Path(base)/x) not in excluded]
        except (OSError,ValueError) as exc: errors.append(str(exc))
        if truncated: break
    return {"candidates":found,"errors":errors,"visited":visited,"truncated":truncated,
            "complete":False,"note":"Candidate discovery only; nested mounts not traversed; no deletion authorization."}

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument("--root",action="append",default=[]); p.add_argument("--output"); p.add_argument("--limit",type=int,default=10000)
    a=p.parse_args()
    if a.limit<1: p.error("positive limit required")
    result=scan(a.root or roots(Path.home()),a.limit)
    result["docker"]=docker()
    result["maps"]=ple_analyzer.scan()
    if a.output: save(a.output,result)
    else: print(json.dumps(result,indent=2))
if __name__=="__main__": main()

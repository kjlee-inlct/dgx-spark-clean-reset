"""알려진 AI 캐시의 용량 계획; 임의 디렉터리 재귀 삭제 금지."""
import json
from pathlib import Path
import manager as m

def candidates(home=None):
    home=(home or Path.home()).resolve()
    out=[]
    # Additional discovery roots are not added to the cleanup allowlist.
    observation_only=(".cache/huggingface/.vllm_cache",".cache/huggingface/xet")
    for name in (".cache/torch",".cache/triton",".triton/cache",".cache/vllm",".nv/ComputeCache",".cache/pip",".cache/uv",*observation_only):
        p=home/name
        if not p.exists(): continue
        if p.resolve()!=p or not p.is_dir() or p.is_mount() or (p/".git").exists():
            out.append({"path":str(p),"status":"PROTECTED_OR_UNKNOWN"}); continue
        try:
            size=m.run(["du","-sx","-B1","--",str(p)],True).stdout.split()[0]
            out.append({"path":str(p),"bytes":int(size),"status":"OBSERVE_ONLY" if name in observation_only else "REVIEW_REQUIRED"})
        except Exception as exc: out.append({"path":str(p),"status":"UNVERIFIED","error":str(exc)})
    return out

if __name__=="__main__": print(json.dumps(candidates(),indent=2))

"""호스트 정리 범위 제한. 임의 경로, 루트 실행 및 마운트 이동을 차단."""
import os
from pathlib import Path
import re
import stat

CACHE_NAMES=(".cache/torch",".cache/triton",".triton/cache",".cache/vllm",".nv/ComputeCache",".cache/pip",".cache/uv")
AI_UNIT=re.compile(r"(ollama|vllm|open-webui|orcarouter|blazux)([-@][a-zA-Z0-9_.-]+)?\.service")

def directory(raw,category,home=None):
    home=(home or Path.home()).resolve()
    p=Path(raw)
    if os.geteuid()==0: raise ValueError("run as ordinary user")
    if not p.is_absolute() or p.resolve()!=p or home not in p.parents:
        raise ValueError("canonical user-home path required")
    relative=p.relative_to(home)
    if category=="cache":
        if str(relative) not in CACHE_NAMES: raise ValueError("not an approved cache root")
    elif category=="venv":
        if not (p/"pyvenv.cfg").is_file() or (p/"pyvenv.cfg").is_symlink():
            raise ValueError("not a verified venv candidate")
        if p.name not in (".venv","venv") and not str(relative).startswith(".virtualenvs/"):
            raise ValueError("unsupported venv location")
        if p==Path(os.environ.get("VIRTUAL_ENV","/nonexistent")).resolve():
            raise ValueError("active virtual environment")
    else: raise ValueError("unsupported directory category")
    if any(x in relative.parts for x in (".git",".ssh",".config",".local","Workspace","workspace")):
        raise ValueError("protected location")
    if any((d/".git").exists() for d in (p,*p.parents) if d==home or home in d.parents):
        raise ValueError("Git tree protected")
    s=p.lstat()
    if not stat.S_ISDIR(s.st_mode) or s.st_uid!=os.getuid() or p.is_mount():
        raise ValueError("unsafe directory")
    return p

def tree_identity(p):
    """트리 메타데이터 fingerprint; 링크는 따라가지 않는다."""
    import hashlib
    h=hashlib.sha256()
    root=p.stat()
    # mountinfo includes bind mounts on the same device, unlike st_dev alone.
    for line in Path("/proc/self/mountinfo").read_text().splitlines():
        fields=line.split()
        if len(fields)<6: raise ValueError("invalid mountinfo")
        mount=Path(re.sub(r"\\([0-7]{3})",lambda m:chr(int(m.group(1),8)),fields[4]))
        if mount==p or p in mount.parents: raise ValueError("nested mount")
    def onerror(exc): raise exc
    for base,dirs,files in os.walk(p,followlinks=False,onerror=onerror):
        for name in sorted(dirs+files):
            x=Path(base)/name
            s=x.lstat()
            if s.st_dev!=root.st_dev or s.st_uid!=os.getuid() or x.name==".git":
                raise ValueError("foreign filesystem/owner or Git metadata")
            if not (stat.S_ISREG(s.st_mode) or stat.S_ISDIR(s.st_mode) or stat.S_ISLNK(s.st_mode)):
                raise ValueError("special file")
            h.update(repr((str(x.relative_to(p)),s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_nlink)).encode())
            if x.is_symlink(): h.update(os.readlink(x).encode())
        dirs.sort()
    return [root.st_dev,root.st_ino,root.st_mtime_ns,h.hexdigest()]

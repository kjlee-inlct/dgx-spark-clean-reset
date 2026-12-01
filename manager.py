#!/usr/bin/env python3
"""DGX 정리 메뉴: 조회, 명시적 계획, 승인 및 실행 기록."""
import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import stat
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
DOCKER = ["docker", "--host", "unix:///var/run/docker.sock"]
ENV = {k:v for k,v in os.environ.items() if k not in ("DOCKER_HOST", "DOCKER_CONTEXT")}
MENU = {"1":"System Audit", "2":"Disk Usage Analysis", "3":"Memory / PLE Analysis",
        "4":"Docker Cleanup", "5":"PLE Cleanup", "6":"AI Model Cleanup",
        "7":"AI Service Cleanup", "8":"Kernel / System Settings Recovery",
        "9":"Clean Reset (Keep Models)", "10":"Clean Reset (Full)",
        "B":"Backup", "R":"Restore", "V":"Verify", "L":"View Logs", "0":"Exit"}

def run(args, capture=False):
    """셸 평가 없이 실행; 실패를 성공으로 처리하지 않는다."""
    return subprocess.run(args, env=ENV, text=True, capture_output=capture,
                          timeout=120, check=True)

def log(event, **fields):
    """실행 결과는 비공개 JSONL 로그에 남긴다."""
    os.umask(0o077)
    directory = ROOT / "logs"
    directory.mkdir(mode=0o700, exist_ok=True)
    with (directory / "operations.jsonl").open("a") as f:
        f.write(json.dumps(dict(time=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                                event=event, **fields), ensure_ascii=False)+"\n")

def docker_command(kind, target):
    patterns = {"container":r"[a-f0-9]{64}", "image":r"sha256:[a-f0-9]{64}",
                "volume":r"[a-zA-Z0-9][a-zA-Z0-9_.-]+", "network":r"[a-f0-9]{64}"}
    if kind not in patterns or not re.fullmatch(patterns[kind], target):
        raise ValueError("정확한 전체 ID 또는 volume 이름 필요")
    if kind == "network" and target in ("bridge","host","none"):
        raise ValueError("기본 네트워크 보호")
    return DOCKER + [kind, "rm", target]

def file_candidate(raw, category):
    """사용자 홈의 정확한 일반 파일만 허용; 디렉터리와 링크는 제외."""
    p = Path(raw)
    home = Path.home().resolve()
    if os.geteuid() == 0:
        raise ValueError("파일 정리는 일반 사용자로 실행")
    if not p.is_absolute() or p.resolve() != p or home not in p.parents:
        raise ValueError("홈 내부의 정규 절대 경로만 허용")
    if p == home or any(x in p.parts for x in (".git",".ssh",".config","Workspace","workspace")):
        raise ValueError("보호 경로")
    if any((d / ".git").exists() for d in p.parents if d != home.parent):
        raise ValueError("Git 작업 트리 보호")
    allowed = {".mmap",".ple",".bin"} if category == "ple" else {".gguf",".safetensors"}
    if p.suffix.lower() not in allowed:
        raise ValueError("지원하지 않는 파일 확장자")
    s = p.lstat()
    if not stat.S_ISREG(s.st_mode) or s.st_uid != os.getuid() or s.st_nlink != 1:
        raise ValueError("소유한 일반 단일 링크 파일만 허용")
    if p.is_mount():
        raise ValueError("마운트 보호")
    return p, (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)

def file_plan(raw, category):
    p, identity = file_candidate(raw,category)
    print(f"PLAN quarantine {p} ({identity[2]} bytes)")
    print("실제 적용은 같은 파일시스템의 격리 폴더로 이동; SSD 공간은 확보되지 않음.")
    return p, identity

def approve(description):
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        raise ValueError("대화형 터미널 필요")
    token = hashlib.sha256(description.encode()).hexdigest()[:12]
    return input(f"승인하려면 APPLY {token} 입력: ") == "APPLY "+token

def quarantine(raw, category, apply=False):
    p, identity = file_plan(raw, category)
    if not apply:
        return
    if not approve(str(p)+str(identity)):
        raise ValueError("취소")
    # lsof가 없거나 권한/조회 오류가 나면 작업하지 않는다.
    if not approve("서비스 종료 및 전체 프로세스 매핑 확인 완료: "+str(p)):
        raise ValueError("취소")
    result = subprocess.run(["lsof","-t","--",str(p)],capture_output=True,text=True,timeout=30)
    if result.returncode != 1 or result.stdout.strip() or result.stderr.strip():
        raise ValueError("사용 중 또는 확인 불가")
    p2, current = file_candidate(raw,category)
    if current != identity or p2 != p:
        raise ValueError("대상 변경됨")
    # 자동 삭제 대신 격리. 다른 파일시스템으로 복사하지 않는다.
    import tempfile
    q = Path(tempfile.mkdtemp(prefix=".dgx-quarantine-",dir=p.parent))
    destination = q / p.name
    log("quarantine_intent", source=str(p), destination=str(destination), identity=identity)
    p.rename(destination)
    log("quarantine_done", source=str(p), destination=str(destination))
    print("격리 완료:",destination)

def docker_remove(kind,target,apply=False):
    cmd = docker_command(kind,target)
    print("PLAN",shlex.join(cmd))
    if not apply:
        return
    # 시스템/공유 리소스 자동 분류 불가: 개별 검토 필수.
    info = run(DOCKER+[kind,"inspect",target],True)
    data = json.loads(info.stdout)[0]
    print("ID/name:",data.get("Id",data.get("Name")))
    print("Labels:",data.get("Labels") or data.get("Config",{}).get("Labels"))
    if kind == "network" and data.get("Name") in ("bridge","host","none"):
        raise ValueError("기본 네트워크 보호")
    if kind == "container" and data.get("State",{}).get("Running"):
        raise ValueError("컨테이너 먼저 정상 종료")
    if not approve("백업 및 기본 서비스 제외 확인 "+shlex.join(cmd)):
        raise ValueError("취소")
    log("docker_intent",command=cmd)
    run(cmd)
    log("docker_done",command=cmd)

def service_plan(unit, apply=False):
    if not re.fullmatch(r"(ollama|vllm|open-webui|orcarouter|blazux)([-@][a-zA-Z0-9_.-]+)?\.service",unit):
        raise ValueError("지원하는 AI 서비스 이름만 허용")
    cmd=["systemctl","--user","disable","--now",unit]
    print("PLAN",shlex.join(cmd))
    if apply:
        info=run(["systemctl","--user","show",unit,"-p","FragmentPath","-p","LoadState"],True)
        print(info.stdout)
        if "LoadState=loaded" not in info.stdout or not approve(shlex.join(cmd)):
            raise ValueError("미확인 또는 취소")
        log("service_intent",unit=unit)
        run(cmd)
        log("service_done",unit=unit)

def overview(keep_models=False):
    print("PLAN: audit -> backup -> stop reviewed AI services -> remove selected Docker resources")
    print("-> quarantine reviewed PLE files ->", "preserve model files" if keep_models else "quarantine selected model files")
    print("-> compare system overrides manually -> operator reboot -> verify")
    print("BLOCKED: bulk execution requires real-device inventory and reviewed targets")

def menu():
    while True:
        print("\n=== DGX Spark Clean Reset Manager | DRY-RUN ===")
        for k,v in MENU.items(): print(f"[{k}] {v}")
        try:
            choice=input("> ").strip().upper()
            if choice=="0": return
            if choice=="1": run(["bash",str(ROOT/"audit.sh")])
            elif choice=="2": run(["df","-hT"]); run(["du","-xhd1",str(Path.home())])
            elif choice=="3": run([sys.executable,str(ROOT/"analyze.py"),"memory"]); run([sys.executable,str(ROOT/"analyze.py"),"ple"])
            elif choice=="4":
                run(DOCKER+["system","df","-v"])
                kind=input("container/image/volume/network (blank cancels): ").strip()
                if kind: docker_remove(kind,input("Exact ID/name: "),False)
            elif choice in ("5","6"):
                raw=input("Absolute file path (blank cancels): ")
                if raw: quarantine(raw,"ple" if choice=="5" else "model")
            elif choice=="7": run([sys.executable,str(ROOT/"analyze.py"),"services"]); unit=input("User AI unit (blank cancels): "); service_plan(unit) if unit else None
            elif choice=="8":
                print("Manual compare only; do not overwrite defaults.")
                run([sys.executable,str(ROOT/"analyze.py"),"kernel"])
            elif choice in ("9","10"): overview(choice=="9")
            elif choice=="B": run(["bash",str(ROOT/"backup.sh")])
            elif choice=="R": run(["bash",str(ROOT/"restore.sh"),input("Backup directory: ")])
            elif choice=="V": run(["bash",str(ROOT/"verify.sh")])
            elif choice=="L":
                p=ROOT/"logs"/"operations.jsonl"
                print(p.read_text() if p.exists() else "No logs")
            else: print("Unknown choice")
        except EOFError: return
        except (ValueError,OSError,subprocess.SubprocessError) as exc:
            print("BLOCKED:",exc)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest="action")
    d=sub.add_parser("docker"); d.add_argument("kind"); d.add_argument("target"); d.add_argument("--apply",action="store_true")
    f=sub.add_parser("file"); f.add_argument("category",choices=["ple","model"]); f.add_argument("path"); f.add_argument("--apply",action="store_true")
    s=sub.add_parser("service"); s.add_argument("unit"); s.add_argument("--apply",action="store_true")
    p=sub.add_parser("plan"); p.add_argument("--keep-models",action="store_true")
    a=parser.parse_args()
    try:
        if a.action=="docker": docker_remove(a.kind,a.target,a.apply)
        elif a.action=="file": quarantine(a.path,a.category,a.apply)
        elif a.action=="service": service_plan(a.unit,a.apply)
        elif a.action=="plan": overview(a.keep_models)
        else: menu()
        return 0
    except (ValueError,OSError,subprocess.SubprocessError) as exc:
        print("BLOCKED:",exc,file=sys.stderr); return 2

if __name__=="__main__":
    sys.exit(main())

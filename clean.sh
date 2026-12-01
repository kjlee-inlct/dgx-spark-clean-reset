#!/usr/bin/env bash
set -euo pipefail
# 기본은 dry-run. 전체 prune 및 호스트 파일 삭제는 금지한다.
mode= apply=0 kind= target=
die(){ echo "$*" >&2; exit 2; }
while (($#)); do
 case "$1" in
  --docker-only|--ple-only|--full|--keep-models) [[ -z $mode ]] || die 'Choose one mode'; mode=$1;;
  --dry-run) apply=0;;
  --apply) apply=1;;
  --container|--image|--volume)
   [[ -z $kind && $# -ge 2 ]] || die 'Specify one exact target'
   kind=$1; target=$2; shift;;
  *) die "Unknown argument: $1";;
 esac
 shift
done
mode=${mode:---full}
if [[ $mode != --docker-only ]]; then
 [[ -z $kind && $apply == 0 ]] || die 'Host cleanup not enabled in v0.1'
 echo "PLAN $mode: audit PLE mappings, mount, services, cache, models and kernel overrides; no changes"
 exit 0
fi
if [[ -z $kind ]]; then
 [[ $apply == 0 ]] || die 'Exact target required'
 echo 'PLAN: select exact container ID, image ID or volume name after audit'
 exit 0
fi
case "$kind" in
 --container) [[ $target =~ ^[a-f0-9]{64}$ ]] || die 'Full container ID required'; cmd=(container rm "$target");;
 --image) [[ $target =~ ^sha256:[a-f0-9]{64}$ ]] || die 'Full image ID required'; cmd=(image rm "$target");;
 --volume) [[ $target =~ ^[a-zA-Z0-9][a-zA-Z0-9_.-]+$ ]] || die 'Invalid volume name'; cmd=(volume rm "$target");;
esac
printf 'PLAN: docker --host unix:///var/run/docker.sock'; printf ' %q' "${cmd[@]}"; printf '\n'
[[ $apply == 1 ]] || exit 0
die "Use wizard.py execute with reviewed plan and backup"

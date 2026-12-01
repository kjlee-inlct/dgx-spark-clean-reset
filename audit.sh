#!/usr/bin/env bash
set -euo pipefail
umask 077
cd -- "$(dirname -- "$0")"
mkdir -p reports
report=$(mktemp reports/audit.XXXXXXXX)
# 명령 실패도 기록하여 미확인 상태를 숨기지 않는다.
run() {
  printf '\n### %s\n' "$*"
  if timeout 60 "$@"; then :; else printf '[UNVERIFIED] rc=%s\n' "$?"; fi
}
{
run cat /etc/os-release
run uname -a
run nvidia-smi
run nvcc --version
run free -h
run swapon --show
run df -hT
run lsblk -f
run cat /proc/cmdline
run cat /proc/meminfo
run sysctl vm.nr_hugepages vm.swappiness vm.overcommit_memory vm.max_map_count vm.min_free_kbytes
run cat /sys/kernel/mm/transparent_hugepage/enabled
run findmnt
run docker context ls
run docker ps -a --no-trunc
run docker images --no-trunc
run docker volume ls
run docker network ls
run docker system df -v
run systemctl list-unit-files --type=service
run systemctl list-units --type=service --state=running
run systemctl list-timers --all
run systemctl --user list-unit-files
run systemctl --user list-timers --all
run crontab -l
run ls -al /etc/sysctl.d /etc/systemd/system /etc/default/grub.d /etc/modprobe.d /etc/profile.d /etc/docker
run ss -lntup
run find /home /opt /mnt /srv /var/lib -xdev -type f -size +100M \( -iname '*ple*' -o -iname '*.mmap' -o -iname '*.safetensors' -o -iname '*.gguf' \) -printf '%s %p\n'
} >"$report" 2>&1
printf 'Audit report: %s\n' "$report"

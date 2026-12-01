#!/usr/bin/env bash
set -uo pipefail
failed=0
check(){ if "$@" >/dev/null 2>&1; then printf 'PASS %s\n' "$*"; else printf 'UNVERIFIED %s\n' "$*"; failed=1; fi; }
check nvidia-smi
check nvcc --version
check docker info
check systemctl is-active ssh
check ip route
echo 'Manual verification: DGX Dashboard, NVIDIA container GPU access, SSH connectivity, PLE mappings, residual files and services.'
echo 'Overall clean reset NOT CERTIFIED'
exit "$failed"

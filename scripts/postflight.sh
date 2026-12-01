#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
[[ $# == 1 ]] || { echo 'Usage: bash scripts/postflight.sh BASELINE_JSON' >&2; exit 2; }
umask 077
mkdir -p reports
out="reports/postflight-$(date -u +%Y%m%dT%H%M%S)-$$"
python3 -m acceptance.runner capture "$out.json"
python3 -m acceptance.runner compare "$1" "$out.json" "$out-compare.json"

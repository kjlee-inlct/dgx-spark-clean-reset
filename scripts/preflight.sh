#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
umask 077
mkdir -p reports
out="reports/baseline-$(date -u +%Y%m%dT%H%M%S)-$$.json"
python3 -m acceptance.runner capture "$out"

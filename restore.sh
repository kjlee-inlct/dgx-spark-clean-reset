#!/usr/bin/env bash
set -euo pipefail
[[ $# == 1 ]] || { echo 'Usage: bash restore.sh BACKUP_DIR' >&2; exit 2; }
cd -- "$1"
sha256sum -c SHA256SUMS
tar -tzf settings.tar.gz
echo 'Manual restore only: compare files and restore individual reviewed settings. No extraction performed.'

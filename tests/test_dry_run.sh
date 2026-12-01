#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
printf '#!/bin/sh\ntouch "%s/called"\nexit 99\n' "$tmp" > "$tmp/docker"
chmod +x "$tmp/docker"
export PATH="$tmp:$PATH"
bash clean.sh
bash clean.sh --ple-only
bash clean.sh --docker-only --volume example_data
if bash clean.sh --full --apply; then exit 1; fi
if bash clean.sh --docker-only --apply; then exit 1; fi
if bash clean.sh --docker-only --volume --force; then exit 1; fi
if bash clean.sh --docker-only --volume example_data --apply </dev/null; then exit 1; fi
[[ ! -e "$tmp/called" ]]
echo 'Dry-run safety checks PASS'

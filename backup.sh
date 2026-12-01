#!/usr/bin/env bash
set -euo pipefail
umask 077
cd -- "$(dirname -- "$0")"
mkdir -p backups
dir=$(mktemp -d backups/settings.XXXXXXXX)
paths=()
for p in etc/fstab etc/sysctl.d etc/systemd/system etc/default/grub etc/default/grub.d etc/modprobe.d etc/profile.d etc/docker; do
  if [[ -e /$p ]]; then paths+=("$p"); fi
done
tar -C / -czf "$dir/settings.tar.gz" -- "${paths[@]}"
(cd "$dir"; sha256sum settings.tar.gz > SHA256SUMS)
printf 'Partial settings backup: %s (not model/volume backup)\n' "$dir"

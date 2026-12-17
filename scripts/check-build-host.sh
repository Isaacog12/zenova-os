#!/usr/bin/env bash
set -euo pipefail

[[ "$(uname -m)" == "x86_64" ]] || {
  echo "Zenova development images currently target x86_64." >&2
  exit 1
}

for cmd in git lb debootstrap xorriso mksquashfs unsquashfs; do
  command -v "$cmd" >/dev/null 2>&1 || {
    echo "Missing build dependency: $cmd" >&2
    exit 1
  }
done

if [[ "$(id -u)" -ne 0 ]]; then
  echo "Run live-build as root (for example, with sudo)." >&2
  exit 1
fi

echo "Zenova build architecture, privileges and required tools are available."
echo "This check does not build or validate a bootable image."

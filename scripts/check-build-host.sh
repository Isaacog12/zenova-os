#!/usr/bin/env bash
set -euo pipefail
[[ "$(uname -m)" == "x86_64" ]] || {
  echo "Zenova development images currently target x86_64." >&2
  exit 1
}
for cmd in git lb debootstrap xorriso; do
  command -v "$cmd" >/dev/null 2>&1 || {
    echo "Missing build dependency: $cmd" >&2
    exit 1
  }
done
echo "Basic Zenova build tools are available."
echo "This check does not build or validate a bootable image."

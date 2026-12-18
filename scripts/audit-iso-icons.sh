#!/usr/bin/env bash
set -Eeuo pipefail
ISO="${1:?Usage: audit-iso-icons.sh zenova.iso}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ART="$ROOT/artifacts/icon-audit"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$ART"
xorriso -osirrox on -indev "$ISO" -extract /live/filesystem.squashfs "$WORK/filesystem.squashfs" >/dev/null 2>&1
unsquashfs -no-progress -d "$WORK/rootfs" "$WORK/filesystem.squashfs" >/dev/null
ZENOVA_ICON_ROOT="$WORK/rootfs/usr/share/icons" ZENOVA_APP_ROOT="$WORK/rootfs/usr/share/applications" ZENOVA_ICON_REPORT="$ART/icon-audit.txt" python3 "$ROOT/scripts/audit-icons.py"
if find "$WORK/rootfs/usr/share/icons/WhiteSur-dark" \( -type f -o -type l \) \( -iname '*apple*' -o -iname '*safari*' -o -iname '*facetime*' -o -iname '*imessage*' \) -print -quit | grep -q .; then
  echo "Apple-branded artwork remains in WhiteSur-dark." >&2
  exit 1
fi
echo "PASS: every ISO desktop entry resolves to WhiteSur or the permitted Adwaita fallback."

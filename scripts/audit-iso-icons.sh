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
ZENOVA_ICON_ROOT="$WORK/rootfs/usr/share/icons" ZENOVA_APP_ROOT="$WORK/rootfs/usr/share/applications" ZENOVA_EXTRA_APP_ROOTS="$WORK/rootfs/usr/local/share/applications:$WORK/rootfs/var/lib/flatpak/exports/share/applications:$WORK/rootfs/var/lib/snapd/desktop/applications:$WORK/rootfs/usr/share/gnome/applications" ZENOVA_ICON_REPORT="$ART/icon-audit.txt" python3 "$ROOT/scripts/audit-icons.py"
for theme in WhiteSur WhiteSur-dark WhiteSur-light; do
  dir="$WORK/rootfs/usr/share/icons/$theme"
  [[ -d "$dir" ]] || continue
  if find "$dir" \( -type f -o -type l \) \( -iname '*apple*' -o -iname '*safari*' -o -iname '*facetime*' -o -iname '*imessage*' \) -print -quit | grep -q .; then
    echo "Apple-branded artwork remains in $theme." >&2
    exit 1
  fi
  if grep -RIlE 'Apple Inc\.|Apple Computer|Safari Browser|FaceTime|iMessage' "$dir" --include='*.svg' | grep -q .; then
    echo "Apple trademark text remains in $theme SVG artwork." >&2
    exit 1
  fi
done
echo "PASS: every ISO desktop entry resolves to WhiteSur or the permitted Adwaita fallback."

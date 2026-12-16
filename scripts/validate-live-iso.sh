#!/usr/bin/env bash
set -euo pipefail

iso="${1:-}"
[[ -n "$iso" && -f "$iso" && -s "$iso" ]] || {
  echo "Usage: $0 /path/to/zenova.iso" >&2
  exit 2
}
for command in xorriso unsquashfs grep stat sha256sum awk; do
  command -v "$command" >/dev/null 2>&1 || {
    echo "Missing ISO validation tool: $command" >&2
    exit 1
  }
done

size="$(stat -c '%s' "$iso")"
(( size >= 100 * 1024 * 1024 )) || {
  echo "ISO is unexpectedly small ($size bytes)." >&2
  exit 1
}

tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT

echo "[1/6] Verifying the complete ISO data area..."
xorriso -indev "$iso" -check_media > "$tmp/media-check.txt" 2>&1 || {
  cat "$tmp/media-check.txt" >&2
  echo "ISO media verification failed; refusing to inspect or publish this image." >&2
  exit 1
}

echo "[2/6] Checking BIOS and UEFI boot catalog entries..."
xorriso -indev "$iso" -report_el_torito plain > "$tmp/boot-catalog.txt" 2>&1
grep -Eiq 'El Torito boot img[[:space:]]*:[[:space:]]*[0-9]+[[:space:]]+BIOS[[:space:]]+y' "$tmp/boot-catalog.txt" || {
  cat "$tmp/boot-catalog.txt" >&2
  echo "Legacy BIOS El Torito boot entry is missing." >&2
  exit 1
}
grep -Eiq 'El Torito boot img[[:space:]]*:[[:space:]]*[0-9]+[[:space:]]+UEFI[[:space:]]+y' "$tmp/boot-catalog.txt" || {
  cat "$tmp/boot-catalog.txt" >&2
  echo "UEFI El Torito boot entry is missing." >&2
  exit 1
}

echo "[3/6] Checking hybrid USB system-area metadata..."
xorriso -indev "$iso" -report_system_area plain > "$tmp/system-area.txt" 2>&1
grep -Eiq 'isohybrid' "$tmp/system-area.txt" || {
  cat "$tmp/system-area.txt" >&2
  echo "Hybrid MBR/GPT USB boot metadata was not detected." >&2
  exit 1
}

echo "[4/6] Extracting the live filesystem image..."
xorriso -osirrox on -indev "$iso" -extract /live/filesystem.squashfs "$tmp/filesystem.squashfs" >/dev/null 2>&1
[[ -s "$tmp/filesystem.squashfs" ]] || {
  echo "The ISO does not contain a readable live/filesystem.squashfs." >&2
  exit 1
}

echo "[5/6] Reading and validating every SquashFS block..."
unsquashfs -t -strict-errors -no-progress "$tmp/filesystem.squashfs"

echo "[6/6] Checking required installer, greeter, welcome and updater files..."
unsquashfs -ll "$tmp/filesystem.squashfs" > "$tmp/filesystem-list.txt"
for required in \
  /usr/bin/calamares \
  /etc/calamares/settings.conf \
  /usr/share/applications/zenova-installer.desktop \
  /usr/bin/zenova-live-greeter \
  /usr/sbin/wlgreet \
  /usr/bin/swaybg \
  /usr/bin/zenova-live-wlgreet-session \
  /usr/bin/rsvg-convert \
  /usr/lib/zenova/live_welcome.py \
  /usr/lib/zenova/update_manager.py \
  /usr/lib/zenova/user_config_migrate.py \
  /usr/lib/systemd/user/zenova-config-migrate.service \
  /etc/greetd/config.toml \
  /etc/zenova/wlgreet.toml \
  /usr/lib/zenova/wlogout-layout \
  /usr/lib/zenova/wlogout-style.css; do
  grep -Fq "$required" "$tmp/filesystem-list.txt" || {
    echo "Required file is missing from the live filesystem: $required" >&2
    exit 1
  }
done

echo "ISO_SHA256=$(sha256sum "$iso" | awk '{print $1}')"
echo "LIVE_ISO_VALIDATION=PASS"

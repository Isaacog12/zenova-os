#!/usr/bin/env bash
set -euo pipefail
umask 077
out="${1:-"$HOME/zenova-hardware-report.txt"}"
mkdir -p "$(dirname "$out")"
{
  echo "Zenova hardware report"
  echo "Generated: $(date -Is)"
  echo
  echo "== Operating system =="
  grep -E '^(NAME|PRETTY_NAME|VERSION_ID|VERSION_CODENAME)=' /etc/os-release 2>/dev/null || true
  echo
  echo "== Kernel and architecture =="
  uname -srmo
  echo
  echo "== CPU =="
  if command -v lscpu >/dev/null 2>&1; then lscpu | grep -E '^(Architecture|CPU\(s\)|Model name|Thread|Core|Socket|Virtualization):' || true; fi
  echo
  echo "== Memory =="
  if command -v free >/dev/null 2>&1; then free -h; fi
  echo
  echo "== Graphics and PCI devices =="
  if command -v lspci >/dev/null 2>&1; then lspci -nnk | grep -E -A3 -B1 'VGA|3D controller|Display controller|Network controller|Audio device' || true; fi
  echo
  echo "== Storage (no UUIDs or serial numbers) =="
  if command -v lsblk >/dev/null 2>&1; then lsblk -o NAME,SIZE,TYPE,RO,TRAN,MODEL; fi
  echo
  echo "== DRM devices =="
  for device in /sys/class/drm/card[0-9]*; do
    [[ -e "$device" ]] || continue
    printf '%s: ' "$(basename "$device")"
    cat "$device/device/vendor" "$device/device/device" 2>/dev/null | tr '\n' ' '
    echo
  done
  echo
  echo "== Radio blocks =="
  if command -v rfkill >/dev/null 2>&1; then rfkill list 2>/dev/null | sed -E 's/([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}/[redacted]/g' || true; fi
  echo
  echo "== Important service states =="
  for service in NetworkManager greetd firewalld apparmor power-profiles-daemon; do
    if command -v systemctl >/dev/null 2>&1; then
      printf '%s: ' "$service"
      systemctl is-active "$service" 2>/dev/null || true
    fi
  done
  echo
  echo "== Session =="
  printf 'XDG_SESSION_TYPE=%s\n' "${XDG_SESSION_TYPE:-unknown}"
  printf 'XDG_CURRENT_DESKTOP=%s\n' "${XDG_CURRENT_DESKTOP:-unknown}"
  echo
  echo "Privacy: this report intentionally omits network names, IP addresses, MAC addresses, disk UUIDs and disk serial numbers."
} > "$out"
chmod 600 "$out"
echo "Report saved to: $out"
echo "Review it before sharing; hardware model names can still identify a device."

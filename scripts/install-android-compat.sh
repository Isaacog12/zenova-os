#!/usr/bin/env bash
set -euo pipefail

if [[ "$(id -u)" -ne 0 ]]; then
  if ! command -v sudo >/dev/null 2>&1; then
    echo "Run this script as root or install sudo first." >&2
    exit 1
  fi
  exec sudo bash "$0" "$@"
fi

if [[ -r /etc/os-release ]]; then
  # shellcheck disable=SC1091
  # shellcheck source=/etc/os-release
  . /etc/os-release
else
  echo "Cannot identify the operating system." >&2
  exit 1
fi
if [[ "${VERSION_CODENAME:-}" != "trixie" ]]; then
  echo "This installer currently targets Debian 13 (Trixie) only." >&2
  exit 1
fi
if [[ "$(dpkg --print-architecture)" != "amd64" ]]; then
  echo "The current Zenova Android runtime profile supports amd64 only." >&2
  exit 1
fi

mem_kib="$(awk '/MemTotal:/ {print $2}' /proc/meminfo)"
mem_gib=$((mem_kib / 1024 / 1024))
if (( mem_gib < 6 )); then
  echo "Warning: this laptop has less than 6 GiB RAM. Android apps may be slow and memory-constrained."
fi

if [[ "${1:-}" != "--yes" ]]; then
  cat <<'NOTICE'
Zenova optional Android compatibility
- Installs Waydroid from Debian Trixie backports.
- Downloads a separate Android system image; this may use several gigabytes.
- Requires working binder/binderfs kernel support and a compatible graphics stack.
- Not recommended as an always-on service on 4 GiB laptops.
- Google Play services are not included by this installer.
NOTICE
  read -r -p "Install and initialize Waydroid? [y/N] " answer
  [[ "$answer" =~ ^[Yy]$ ]] || { echo "Cancelled."; exit 0; }
fi

install -d -m 0755 /etc/apt/sources.list.d
printf '%s\n' 'deb https://deb.debian.org/debian trixie-backports main' > /etc/apt/sources.list.d/zenova-backports.list
apt-get update
apt-get install -y -t trixie-backports waydroid

if ! grep -q 'nodev[[:space:]]\+binder' /proc/filesystems; then
  modprobe binder_linux || {
    echo "The running kernel does not expose binder/binderfs support. Waydroid cannot start." >&2
    exit 1
  }
fi
if ! grep -q 'nodev[[:space:]]\+binder' /proc/filesystems; then
  echo "Binder support is still unavailable after loading binder_linux. Waydroid cannot start." >&2
  exit 1
fi

if [[ ! -f /var/lib/waydroid/images/system.img ]]; then
  waydroid init
fi
systemctl enable --now waydroid-container.service

echo "Waydroid is initialized. Start a Waydroid session from your desktop; APK support is best-effort and hardware-dependent."

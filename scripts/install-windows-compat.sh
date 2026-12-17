#!/usr/bin/env bash
set -euo pipefail

if [[ "$(id -u)" -ne 0 ]]; then
  if ! command -v sudo >/dev/null 2>&1; then
    echo "Run this script as root or install sudo first." >&2
    exit 1
  fi
  exec sudo bash "$0" "$@"
fi

if ! command -v apt-get >/dev/null 2>&1 || ! command -v dpkg >/dev/null 2>&1; then
  echo "This optional compatibility installer requires Debian/apt." >&2
  exit 1
fi

if [[ "${1:-}" != "--yes" ]]; then
  cat <<'NOTICE'
Zenova optional Windows compatibility
- Wine can run many Windows desktop applications, but not every application.
- Kernel drivers, some anti-cheat systems and some DRM-protected applications
  will not work reliably.
- This installs 32-bit compatibility libraries and may use significant disk space.
- It does not download or install Windows applications for you.
NOTICE
  read -r -p "Install Wine and Winetricks? [y/N] " answer
  [[ "$answer" =~ ^[Yy]$ ]] || { echo "Cancelled."; exit 0; }
fi

dpkg --add-architecture i386
apt-get update
apt-get install -y --no-install-recommends wine wine64 wine32:i386 winetricks

cat <<'DONE'
Wine is installed. Log out of the root shell and initialize Wine as your normal
desktop user with: wineboot --init
Never run Windows applications as root.
DONE

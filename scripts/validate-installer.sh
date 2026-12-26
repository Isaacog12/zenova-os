#!/usr/bin/env bash
# Zenova Setup (own installer, no Calamares): files, syntax, unit tests of the partition rules.
set -Eeuo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
inst=config/includes.chroot/usr/lib/zenova/installer
for f in engine.py logic.py wizard.py; do
  [[ -s "$inst/$f" ]] || { echo "missing $inst/$f" >&2; exit 1; }
  python3 -m py_compile "$inst/$f"
done
sh -n config/includes.chroot/usr/local/bin/zenova-install
[[ -x config/includes.chroot/usr/local/bin/zenova-install ]] || { echo "zenova-install must be executable" >&2; exit 1; }
[[ -x config/includes.chroot/usr/local/sbin/zenova-grub-install ]] || { echo "zenova-grub-install must be executable" >&2; exit 1; }
! grep -qx calamares config/package-lists/*.chroot || { echo "calamares must not be in the package lists" >&2; exit 1; }
[[ ! -e config/includes.chroot/etc/calamares ]] || { echo "stale Calamares configuration present" >&2; exit 1; }
find "$inst" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null || true
python3 -m unittest tests.test_zenova_installer
echo "Installer checks passed."

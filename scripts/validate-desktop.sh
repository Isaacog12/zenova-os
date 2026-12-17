#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
packages="$root/config/package-lists/zenova-desktop.list.chroot"
[[ -s "$packages" ]]
for package in labwc calamares lxpolkit xfsprogs waybar wofi foot thunar greetd tuigreet pipewire wireplumber; do
  grep -qx "$package" "$packages" || { echo "Missing desktop package: $package" >&2; exit 1; }
done
for file in \
  "$root/config/includes.chroot/etc/skel/.config/labwc/rc.xml" \
  "$root/config/includes.chroot/etc/skel/.config/labwc/menu.xml" \
  "$root/config/includes.chroot/etc/skel/.config/waybar/config" \
  "$root/config/includes.chroot/etc/skel/.config/labwc/autostart" \
  "$root/config/includes.chroot/etc/greetd/config.toml" \
  "$root/config/includes.chroot/usr/share/applications/zenova-installer.desktop" \
  "$root/config/includes.chroot/usr/share/applications/zenova-update-manager.desktop"; do
  test -s "$file" || { echo "Missing desktop config: $file" >&2; exit 1; }
done
python3 - "$root" <<'PY'
import json, pathlib, sys, xml.etree.ElementTree as ET
root = pathlib.Path(sys.argv[1])
json.loads((root / "config/includes.chroot/etc/skel/.config/waybar/config").read_text())
ET.parse(root / "config/includes.chroot/etc/skel/.config/labwc/rc.xml")
ET.parse(root / "config/includes.chroot/etc/skel/.config/labwc/menu.xml")
print("Zenova desktop configuration syntax: OK")
PY

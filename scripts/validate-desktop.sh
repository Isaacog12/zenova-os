#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
packages="$root/config/package-lists/zenova-desktop.list.chroot"

[[ -s "$packages" ]]
for package in labwc calamares lxpolkit xfsprogs waybar wofi foot thunar greetd tuigreet pipewire wireplumber swaybg swaylock; do
  grep -qx "$package" "$packages" || { echo "Missing desktop package: $package" >&2; exit 1; }
done

for file in \
  "$root/config/includes.chroot/etc/skel/.config/labwc/rc.xml" \
  "$root/config/includes.chroot/etc/skel/.config/labwc/menu.xml" \
  "$root/config/includes.chroot/etc/skel/.config/waybar/config" \
  "$root/config/includes.chroot/etc/skel/.config/labwc/autostart" \
  "$root/config/includes.chroot/etc/greetd/config.toml" \
  "$root/config/includes.chroot/usr/local/bin/zenova-session" \
  "$root/config/includes.chroot/usr/local/bin/zenova-wallpaper" \
  "$root/config/includes.chroot/usr/local/bin/zenova-lock" \
  "$root/config/includes.chroot/usr/lib/zenova/launcher.py" \
  "$root/config/includes.chroot/usr/share/backgrounds/zenova-dawn.svg" \
  "$root/config/includes.chroot/usr/share/backgrounds/zenova-day.svg" \
  "$root/config/includes.chroot/usr/share/backgrounds/zenova-dusk.svg" \
  "$root/config/includes.chroot/usr/share/backgrounds/zenova-night.svg" \
  "$root/config/includes.chroot/usr/share/applications/zenova-launcher.desktop" \
  "$root/config/includes.chroot/usr/share/applications/zenova-control-center.desktop" \
  "$root/config/includes.chroot/usr/share/applications/zenova-installer.desktop" \
  "$root/config/includes.chroot/usr/share/applications/zenova-update-manager.desktop"; do
  test -s "$file" || { echo "Missing desktop config: $file" >&2; exit 1; }
done

python3 - "$root" <<'PY'
import json
import pathlib
import sys
import tomllib
import xml.etree.ElementTree as ET
import yaml

root = pathlib.Path(sys.argv[1])

# Parse the Waybar JSON and all shipped Labwc / firewalld XML files.
waybar = json.loads((root / "config/includes.chroot/etc/skel/.config/waybar/config").read_text())
assert waybar["position"] == "bottom", "Zenova dock must be at the bottom"
assert "custom/launcher" in waybar["modules-center"], "Zenova Launchpad missing from dock"
assert "wlr/taskbar" in waybar["modules-center"], "Open-window icons missing from dock"

for relative in (
    "config/includes.chroot/etc/skel/.config/labwc/rc.xml",
    "config/includes.chroot/etc/skel/.config/labwc/menu.xml",
    "config/includes.chroot/etc/firewalld/zones/public.xml",
    "config/includes.chroot/usr/share/backgrounds/zenova-dawn.svg",
    "config/includes.chroot/usr/share/backgrounds/zenova-day.svg",
    "config/includes.chroot/usr/share/backgrounds/zenova-dusk.svg",
    "config/includes.chroot/usr/share/backgrounds/zenova-night.svg",
):
    ET.parse(root / relative)

# Parse the greetd TOML and Calamares YAML configuration files.
tomllib.loads((root / "config/includes.chroot/etc/greetd/config.toml").read_text())
for relative in (
    "config/includes.chroot/etc/calamares/settings.conf",
    "config/includes.chroot/etc/calamares/branding/zenova/branding.desc",
    "config/includes.chroot/etc/calamares/modules/bootloader.conf",
    "config/includes.chroot/etc/calamares/modules/mount.conf",
    "config/includes.chroot/etc/calamares/modules/partition.conf",
    "config/includes.chroot/etc/calamares/modules/unpackfs.conf",
):
    yaml.safe_load((root / relative).read_text())

import py_compile
py_compile.compile(
    str(root / "config/includes.chroot/usr/lib/zenova/launcher.py"),
    doraise=True,
)
py_compile.compile(
    str(root / "config/includes.chroot/usr/lib/zenova/control_center.py"),
    doraise=True,
)
print("Zenova desktop, dock, launcher, wallpapers, firewall and Calamares configuration syntax: OK")
PY

if command -v desktop-file-validate >/dev/null 2>&1; then
  desktop-file-validate \
    "$root/config/includes.chroot/usr/share/applications/zenova-control-center.desktop" \
    "$root/config/includes.chroot/usr/share/applications/zenova-installer.desktop" \
    "$root/config/includes.chroot/usr/share/applications/zenova-update-manager.desktop" \
    "$root/config/includes.chroot/usr/share/applications/zenova-launcher.desktop"
fi

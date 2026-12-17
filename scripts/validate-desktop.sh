#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
packages="$root/config/package-lists/zenova-desktop.list.chroot"
dconf="$root/config/includes.chroot/etc/dconf/db/local.d/00-zenova"
wallpaper="$root/config/includes.chroot/usr/local/bin/zenova-wallpaper"

[[ -s "$packages" && -s "$dconf" && -s "$wallpaper" ]]
for package in gnome-shell gnome-session mutter gdm3 gnome-control-center nautilus gnome-software gnome-software-plugin-flatpak gnome-shell-extension-dashtodock gnome-shell-extension-blur-my-shell gnome-shell-extension-appindicator fonts-inter papirus-icon-theme calamares; do
  grep -qx "$package" "$packages" || { echo "Missing GNOME desktop package: $package" >&2; exit 1; }
done

for forbidden in labwc waybar wofi thunar greetd tuigreet swaybg; do
  if grep -qx "$forbidden" "$packages"; then
    echo "Forbidden legacy desktop package remains active: $forbidden" >&2
    exit 1
  fi
done

for wallpaper_name in zenova-dawn.svg zenova-day.svg zenova-dusk.svg zenova-night.svg; do
  test -s "$root/config/includes.chroot/usr/share/backgrounds/$wallpaper_name" || {
    echo "Missing original Zenova wallpaper: $wallpaper_name" >&2
    exit 1
  }
done

grep -Fq "button-layout='close,minimize,maximize:'" "$dconf"
grep -Fq "dash-max-icon-size=64" "$dconf"
grep -Fq "magnification=true" "$dconf"
grep -Fq "blur-my-shell@aunetx" "$dconf"
grep -Fq "dash-to-dock@micxgx.gmail.com" "$dconf"

bash -n "$wallpaper"
python3 - "$root" <<'PY'
import pathlib, sys, tomllib, xml.etree.ElementTree as ET, yaml
root = pathlib.Path(sys.argv[1])
for rel in (
    "config/includes.chroot/etc/calamares/settings.conf",
    "config/includes.chroot/etc/calamares/branding/zenova/branding.desc",
    "config/includes.chroot/etc/calamares/modules/bootloader.conf",
    "config/includes.chroot/etc/calamares/modules/mount.conf",
    "config/includes.chroot/etc/calamares/modules/partition.conf",
    "config/includes.chroot/etc/calamares/modules/unpackfs.conf",
):
    yaml.safe_load((root / rel).read_text())
for rel in (
    "config/includes.chroot/usr/share/backgrounds/zenova-dawn.svg",
    "config/includes.chroot/usr/share/backgrounds/zenova-day.svg",
    "config/includes.chroot/usr/share/backgrounds/zenova-dusk.svg",
    "config/includes.chroot/usr/share/backgrounds/zenova-night.svg",
):
    ET.parse(root / rel)
print("GNOME desktop foundation and Calamares configuration syntax: OK")
PY

if grep -RIlE 'labwc|waybar|wofi|thunar|tuigreet|swaybg' "$root/config/includes.chroot/etc/skel" "$root/config/includes.chroot/usr/local/bin" 2>/dev/null | grep -q .; then
  echo "Legacy desktop startup references remain in active skeleton or local-bin files." >&2
  exit 1
fi

echo "Static GNOME foundation checks passed. This is NOT a visual or runtime acceptance result."

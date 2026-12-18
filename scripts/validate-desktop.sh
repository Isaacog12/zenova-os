#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
packages="$root/config/package-lists/zenova-desktop.list.chroot"
dconf="$root/config/includes.chroot/etc/dconf/db/local.d/00-zenova"
profile="$root/config/includes.chroot/etc/dconf/profile/user"
wallpaper="$root/config/includes.chroot/usr/local/bin/zenova-wallpaper"
icon_installer="$root/config/includes.chroot/usr/local/bin/zenova-install-icon-theme"
hook="$root/config/hooks/normal/010-enable-gdm.hook.chroot"

[[ -s "$packages" && -s "$dconf" && -s "$profile" && -s "$wallpaper" && -s "$icon_installer" && -s "$hook" ]]
for package in gnome-shell gnome-session mutter gdm3 gnome-control-center nautilus gnome-software gnome-software-plugin-flatpak gnome-shell-extension-blur-my-shell gnome-shell-extension-appindicator fonts-inter adwaita-icon-theme calamares unzip dconf-cli libglib2.0-bin; do
  grep -qx "$package" "$packages" || { echo "Missing GNOME desktop package: $package" >&2; exit 1; }
done

# WhiteSur is installed from a checksum-pinned upstream release by the live-build hook.
# Papirus is intentionally not a dependency: Zenova uses WhiteSur with Adwaita fallback.
grep -Fq 'ICON_SHA256="4138dbfcaed118b2d5550e22a24a2b36eca51ab3573bcf178449ebf9f4ce1f85"' "$icon_installer" || {
  echo "WhiteSur icon installer is missing its pinned release checksum." >&2
  exit 1
}
grep -Fq -- '--name WhiteSur' "$icon_installer" || {
  echo "WhiteSur icon theme installation is not configured." >&2
  exit 1
}
if grep -qx 'papirus-icon-theme' "$packages"; then
  echo "Obsolete Papirus package must not be included in the GNOME image." >&2
  exit 1
fi

legacy_tmpfiles="$root/config/includes.chroot/etc/tmpfiles.d/zenova-tuigreet.conf"
if [[ -e "$legacy_tmpfiles" ]]; then
  echo "Stale tuigreet tmpfiles rule must not ship in the GNOME/GDM image." >&2
  exit 1
fi

for forbidden in labwc waybar wofi thunar greetd tuigreet swaybg swaylock mako-notifier wdisplays; do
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
grep -Fq "animation-magnify=0.35" "$dconf"
grep -Fq "icon-size=64.0" "$dconf"
grep -Fq "trash-icon=true" "$dconf"
grep -Fq "dash2dock-lite@icedman.github.com" "$dconf"
grep -Fq "blur-my-shell@aunetx" "$dconf"
grep -Fq "user-db:user" "$profile" || { echo "Writable user dconf database is missing." >&2; exit 1; }
grep -Fq "system-db:local" "$profile"
grep -Fq "40df45f7da7672031227b0ea70ab94495c603ab92e373c09a3a1328ad31cfa64" "$hook"
grep -Fq 'GNOME_SHELL_VERSION="48"' "$hook" || {
  echo "Dash2Dock hook must enforce the target GNOME Shell 48 compatibility metadata." >&2
  exit 1
}
grep -Fq 'metadata.get("shell-version", [])' "$hook" || {
  echo "Dash2Dock hook must reject releases without declared GNOME Shell compatibility." >&2
  exit 1
}

bash -n "$wallpaper"
sh -n "$hook"
python3 - "$root" <<'PY'
import pathlib, sys, xml.etree.ElementTree as ET, yaml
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

if grep -RIlE 'labwc|waybar|wofi|thunar|tuigreet|swaybg|swaylock' "$root/config/includes.chroot/etc/skel" "$root/config/includes.chroot/usr/local/bin" 2>/dev/null | grep -q .; then
  echo "Legacy desktop startup references remain in active skeleton or local-bin files." >&2
  exit 1
fi

echo "Static GNOME foundation checks passed. This is NOT a visual or runtime acceptance result."

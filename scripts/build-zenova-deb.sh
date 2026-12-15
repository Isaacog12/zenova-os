#!/usr/bin/env bash
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
version="${1:-${ZENOVA_PACKAGE_VERSION:-0.1.0~dev1}}"
output_dir="${2:-$root/dist/packages}"
template="$root/packaging/zenova-desktop/control"
source_root="$root/config/includes.chroot"

command -v dpkg-deb >/dev/null 2>&1 || {
  echo "dpkg-deb is required (install the dpkg-dev package)." >&2
  exit 1
}
command -v dpkg >/dev/null 2>&1 || {
  echo "dpkg is required to validate Debian package versions." >&2
  exit 1
}
[[ -s "$template" ]] || { echo "Missing package control template: $template" >&2; exit 1; }
dpkg --validate-version "$version" >/dev/null || {
  echo "Invalid Debian package version: $version" >&2
  exit 1
}

stage="$(mktemp -d)"
trap 'rm -rf "$stage"' EXIT
pkg="$stage/zenova-desktop"
install -d "$pkg/DEBIAN" "$pkg/usr/lib/zenova" "$pkg/usr/lib/systemd/user" "$pkg/usr/bin" "$pkg/usr/share/applications" "$pkg/etc/zenova" "$pkg/usr/share/backgrounds/zenova/lock"

sed "s/@VERSION@/$version/g" "$template" > "$pkg/DEBIAN/control"
install -m 0644 "$source_root/etc/zenova/defaults.json" "$pkg/etc/zenova/defaults.json"

for name in dock.py launcher.py workspace_switcher.py settings.py control_center.py first_run.py update_manager.py wallpaper.py lock_screen.py installer_setup.py setup_wizard.py recovery.py recovery_center.py security_center.py; do
  source="$source_root/usr/lib/zenova/$name"
  [[ -s "$source" ]] || { echo "Missing Zenova component: $source" >&2; exit 1; }
  install -m 0644 "$source" "$pkg/usr/lib/zenova/$name"
done

for wallpaper in "$source_root"/usr/share/backgrounds/zenova/*.svg "$source_root"/usr/share/backgrounds/zenova/lock/*.svg; do
  [[ -s "$wallpaper" ]] || { echo "Missing Zenova wallpaper asset: $wallpaper" >&2; exit 1; }
  relative="${wallpaper#"$source_root"/}"
  install -D -m 0644 "$wallpaper" "$pkg/$relative"
done

desktop_entry="$source_root/usr/share/applications/zenova-update-manager.desktop"
[[ -s "$desktop_entry" ]] || { echo "Missing update-manager desktop entry." >&2; exit 1; }
install -m 0644 "$desktop_entry" "$pkg/usr/share/applications/zenova-update-manager.desktop"
for helper in zenova-windows-app zenova-winetricks zenova-update-notify; do
  install -m 0755 "$source_root/usr/bin/$helper" "$pkg/usr/bin/$helper"
done
for unit in zenova-update-notify.service zenova-update-notify.timer; do
  install -m 0644 "$source_root/usr/lib/systemd/user/$unit" "$pkg/usr/lib/systemd/user/$unit"
done
setup_entry="$source_root/usr/share/applications/zenova-setup.desktop"
[[ -s "$setup_entry" ]] || { echo "Missing setup desktop entry." >&2; exit 1; }
install -m 0644 "$setup_entry" "$pkg/usr/share/applications/zenova-setup.desktop"
for entry in zenova-lock-screen.desktop zenova-control-center.desktop zenova-launcher.desktop zenova-workspaces.desktop zenova-recovery.desktop zenova-security-center.desktop zenova-windows-installer.desktop zenova-winetricks.desktop; do
  source_entry="$source_root/usr/share/applications/$entry"
  [[ -s "$source_entry" ]] || { echo "Missing desktop entry: $entry" >&2; exit 1; }
  install -m 0644 "$source_entry" "$pkg/usr/share/applications/$entry"
done

mkdir -p "$output_dir"
output="$output_dir/zenova-desktop_${version}_all.deb"
dpkg-deb --root-owner-group --build "$pkg" "$output" >/dev/null
dpkg-deb --info "$output" >/dev/null
echo "Built Zenova desktop package: $output"

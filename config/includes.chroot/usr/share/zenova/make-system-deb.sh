#!/bin/sh
# Usage: make-system-deb.sh VERSION ROOT OUTPUT.deb
set -eu
v=$1; root=$(cd "$2" && pwd); out=$3; w=$(mktemp -d); trap 'rm -rf "$w"' EXIT
for p in usr/lib/zenova usr/share/zenova usr/share/plymouth/themes/zenova usr/local/bin/zenova-launchpad \
  usr/local/bin/zenova-wallpaper usr/share/applications/zenova-control-center.desktop \
  usr/share/applications/zenova-update-manager.desktop etc/default/grub.d/20-zenova-splash.cfg; do
  mkdir -p "$w/$(dirname $p)"; cp -a "$root/$p" "$w/$p"
done
mkdir "$w/DEBIAN"
printf 'Package: zenova-system\nVersion: %s\nArchitecture: all\nMaintainer: Zenova OS <noreply@github.com>\nDepends: python3, python3-gi, gpgv\nReplaces: zenova-dock-performance\nDescription: Zenova OS desktop, Settings and branding\n' "$v" > "$w/DEBIAN/control"
printf '#!/bin/sh\nset -e\nsh /usr/share/zenova/brand.sh\nupdate-initramfs -u || true\nupdate-grub || true\n' > "$w/DEBIAN/postinst"
chmod 755 "$w" "$w/DEBIAN/postinst"
dpkg-deb --root-owner-group --build "$w" "$out" >/dev/null

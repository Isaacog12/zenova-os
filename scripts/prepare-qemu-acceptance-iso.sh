#!/usr/bin/env bash
# Inject acceptance-only Calamares automation into a disposable copy of the ISO.
set -Eeuo pipefail
ISO="${1:?Usage: prepare-qemu-acceptance-iso.sh INPUT.iso OUTPUT.iso}"
OUT="${2:?Usage: prepare-qemu-acceptance-iso.sh INPUT.iso OUTPUT.iso}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
for cmd in xorriso unsquashfs mksquashfs; do command -v "$cmd" >/dev/null || { echo "Missing $cmd" >&2; exit 1; }; done
[[ -s "$ISO" ]] || { echo "Input ISO missing: $ISO" >&2; exit 1; }
mkdir -p "$(dirname "$OUT")"
SQUASH="$WORK/filesystem.squashfs"
ROOTFS="$WORK/rootfs"
xorriso -osirrox on -indev "$ISO" -extract /live/filesystem.squashfs "$SQUASH" >/dev/null 2>&1
[[ -s "$SQUASH" ]] || { echo "Could not extract live/filesystem.squashfs" >&2; exit 1; }
unsquashfs -no-progress -d "$ROOTFS" "$SQUASH" >/dev/null
for path in "$ROOTFS/usr/local/sbin/zenova-qemu-acceptance" "$ROOTFS/etc/xdg/autostart/zenova-qemu-acceptance.desktop" "$ROOTFS/etc/calamares-acceptance"; do
  [[ ! -e "$path" ]] || { echo "Production ISO unexpectedly contains test-only hook: $path" >&2; exit 1; }
done
install -d "$ROOTFS/etc/calamares-acceptance/modules" "$ROOTFS/etc/calamares-acceptance/branding" "$ROOTFS/etc/xdg/autostart" "$ROOTFS/usr/local/sbin" "$ROOTFS/etc/polkit-1/rules.d"
cp -a "$ROOTFS/etc/calamares/modules/." "$ROOTFS/etc/calamares-acceptance/modules/"
cp -a "$ROOTFS/etc/calamares/branding/zenova" "$ROOTFS/etc/calamares-acceptance/branding/"
cp "$ROOT/tests/qemu-acceptance/settings.conf" "$ROOTFS/etc/calamares-acceptance/settings.conf"
cp "$ROOT/tests/qemu-acceptance/shellprocess-acceptance-user.conf" "$ROOTFS/etc/calamares-acceptance/modules/"
cp "$ROOT/tests/qemu-acceptance/shellprocess-acceptance-cleanup.conf" "$ROOTFS/etc/calamares-acceptance/modules/"
cp "$ROOT/tests/qemu-acceptance/zenova-qemu-acceptance.desktop" "$ROOTFS/etc/xdg/autostart/"
cp "$ROOT/tests/qemu-acceptance/60-zenova-qemu-acceptance.rules" "$ROOTFS/etc/polkit-1/rules.d/"
install -m 0755 "$ROOT/tests/qemu-acceptance/zenova-qemu-acceptance.py" "$ROOTFS/usr/local/sbin/zenova-qemu-acceptance"
rm -f "$ROOTFS/etc/xdg/autostart/zenova-installer.desktop"
cat > "$ROOTFS/etc/dconf/db/local.d/99-zenova-qemu-acceptance" <<'EOF'
[org/gnome/desktop/media-handling]
automount=false
automount-open=false
EOF
chroot "$ROOTFS" usermod -aG dialout zenova
chroot "$ROOTFS" dconf update
mksquashfs "$ROOTFS" "$WORK/filesystem.new.squashfs" -noappend -comp xz -b 1M >/dev/null
cp "$ISO" "$OUT"
xorriso -indev "$ISO" -outdev "$OUT" -boot_image any replay -map "$WORK/filesystem.new.squashfs" /live/filesystem.squashfs -commit >/dev/null 2>&1
echo "Created acceptance-only ISO: $OUT"

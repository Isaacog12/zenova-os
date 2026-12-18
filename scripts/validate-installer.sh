#!/usr/bin/env bash
# Static checks for the Calamares installer and UEFI dual-boot configuration.
set -Eeuo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
python3 - <<'PY'
from pathlib import Path
import sys

root = Path(".")
failures = []
def read(path):
    p = root / path
    if not p.is_file():
        failures.append(f"missing required file: {path}")
        return ""
    return p.read_text()

branding = read("config/includes.chroot/etc/calamares/branding/zenova/branding.desc")
slide = read("config/includes.chroot/etc/calamares/branding/zenova/show.qml")
settings = read("config/includes.chroot/etc/calamares/settings.conf")
mount = read("config/includes.chroot/etc/calamares/modules/mount.conf")
partition = read("config/includes.chroot/etc/calamares/modules/partition.conf")
bootloader = read("config/includes.chroot/etc/calamares/modules/bootloader.conf")
launcher = read("config/includes.chroot/usr/share/applications/zenova-installer.desktop")
packages = read("config/package-lists/zenova-desktop.list.chroot")
osprobe = read("config/includes.chroot/etc/default/grub.d/zenova-os-prober.cfg")

for key in ('slideshow: "show.qml"', "slideshowAPI: 2"):
    if key not in branding: failures.append(f"Calamares branding missing {key}")
if "Presentation {" not in slide or "centeredText:" not in slide:
    failures.append("Calamares slideshow is not a valid Zenova presentation")
for package in ("calamares", "grub-efi-amd64", "grub-efi-amd64-bin",
                "grub-efi-amd64-signed", "shim-signed", "efibootmgr", "os-prober"):
    if f"\n{package}\n" not in f"\n{packages}\n":
        failures.append(f"installer image package missing: {package}")
for mountpoint in ("/proc", "/sys", "/dev", "/dev/pts", "/run", "/sys/firmware/efi/efivars"):
    if f"mountPoint: {mountpoint}" not in mount:
        failures.append(f"Calamares target mount missing: {mountpoint}")
if mount.count("efi: true") != 1:
    failures.append("efivarfs must have exactly one efi: true mount")
for step in ("- partition", "- mount", "- unpackfs", "- fstab", "- initramfs", "- bootloader"):
    if step not in settings: failures.append(f"Calamares execution sequence missing {step}")
if settings.index("- mount") > settings.index("- unpackfs"):
    failures.append("Calamares must mount target filesystems before unpackfs")
if settings.index("- fstab") > settings.index("- initramfs"):
    failures.append("Calamares must configure fstab before initramfs")
if "mountPoint: /boot/efi" not in partition or "allowedFilesystemTypes: [fat32]" not in partition:
    failures.append("EFI partition must mount at /boot/efi and use FAT32")
if "efiBootLoader: grub" not in bootloader or "efiBootloaderId: debian" not in bootloader:
    failures.append("UEFI bootloader must use GRUB with Debian's signed vendor path")
if "installEFIFallback: false" not in bootloader:
    failures.append("installer must not overwrite the existing EFI fallback loader")
if "Exec=pkexec /usr/bin/calamares" not in launcher or "TryExec=/usr/bin/calamares" not in launcher:
    failures.append("installer launcher must use the absolute Calamares path via pkexec")
if "GRUB_DISABLE_OS_PROBER=false" not in osprobe:
    failures.append("Windows dual-boot discovery must remain enabled")

if failures:
    for failure in failures: print(f"FAIL: {failure}", file=sys.stderr)
    raise SystemExit(1)
print("Zenova installer configuration checks: OK")
PY

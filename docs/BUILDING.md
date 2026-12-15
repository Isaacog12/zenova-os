# Building the First Development Image

This is an experimental live image, not the final installer or desktop release.

## Recommended build environment
Use a disposable Debian 13/Trixie x86-64 VM with at least 8 GB RAM and 40 GB free disk.

Install:
```bash
sudo apt update
sudo apt install live-build debootstrap squashfs-tools xorriso
```

From the repository root:
```bash
sudo lb config \
  --distribution trixie \
  --architectures amd64 \
  --binary-images iso-hybrid \
  --debian-installer none \
  --archive-areas "main contrib non-free non-free-firmware" \
  --bootappend-live "boot=live components hostname=zenova username=zenova locales=en_US.UTF-8 keyboard-layouts=us"
sudo lb build
```

The first image is a minimal live-system engineering baseline. It does not yet contain the finished Zenova desktop, graphical installer, Windows/Android runtimes or production signing infrastructure.

## Test safely
Boot the ISO in QEMU using a disposable virtual disk. Do not test partitioning against a physical laptop disk. Record boot logs, memory use, device detection, networking and shutdown behavior.

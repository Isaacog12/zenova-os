# Zenova OS

**A New Era of Computing.**

Zenova is an experimental, security-first Linux operating system for x86-64 laptops with 4 GB RAM or more. Integrated graphics are sufficient; a dedicated GPU is optional.

> **Development status:** early engineering scaffold. The current target is a minimal Debian 13 (Trixie) live development image. This repository does not yet contain a finished desktop, graphical installer, or production-ready OS.

## Product goals
- Modern, custom Zenova desktop with a lightweight 4 GB memory profile.
- Dual-boot-first guided installer that protects existing operating systems and user data.
- Linux applications through native packages and Flatpak; AppImage support.
- Optional Windows compatibility through the documented Wine installer; Android runtime remains a future milestone.
- Optional Windows compatibility through Wine/Proton.
- Optional Android runtime where hardware and kernel support permit.
- Signed updates, disk encryption, sandboxing, firewall defaults and a secure boot chain where supported.

## Initial platform
- Debian 13 (Trixie), amd64
- systemd, Wayland/XWayland
- open-source kernel and Mesa drivers where available
- Btrfs or ext4; optional LUKS2 encryption
- lightweight labwc/Wayland desktop integration is in progress; see `docs/DESKTOP.md`

## Repository map
- `config/`: live-build configuration, base packages, desktop profile and user defaults
- `docs/`: architecture, desktop, security, hardware, compatibility and installer requirements
- `scripts/`: validation and release-integrity helpers
- `.github/workflows/`: CI build workflow

## Build the development live image
Use a disposable Debian 13 x86-64 VM with at least 8 GB RAM and 40 GB free disk. Do not use a 4 GB target laptop as the image build host.

Install tools:
```bash
sudo apt update
sudo apt install live-build debootstrap squashfs-tools xorriso
```

Then, from the repository root:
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

This produces an **experimental live image**, not the final installable release. Test only in QEMU with disposable virtual disks.

## Safety
Never test partitioning against a physical disk during early development. The future installer must preview all disk changes, revalidate disk identity immediately before execution, and require explicit confirmation for every destructive operation.

## Milestones
See [docs/ROADMAP.md](docs/ROADMAP.md).
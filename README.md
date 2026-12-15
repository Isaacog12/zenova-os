# Zenova OS

**A New Era of Computing.**

Zenova is an experimental, security-first Linux operating system for x86-64 laptops with 4 GB RAM or more. Integrated graphics are sufficient; a dedicated GPU is optional.

> **Development status:** pre-alpha. The repository now contains a Debian 13 live-image configuration, a lightweight Wayland desktop baseline, a first Zenova Control Center, and a non-destructive installer preview. It does not yet contain a production installer or a tested/released operating system. No successful ISO boot has been verified yet.

## Product goals
- Modern, custom Zenova desktop with a lightweight 4 GB memory profile.
- Dual-boot-first guided installer that protects existing operating systems and user data.
- Linux applications through native packages and Flatpak; AppImage support.
- Optional Windows compatibility through Wine/Proton; not every application is compatible.
- Optional Android runtime where hardware and kernel support permit.
- Signed updates, disk encryption, sandboxing, firewall defaults and a secure boot chain where supported.

## Initial platform
- Debian 13 (Trixie), amd64
- systemd, Wayland/XWayland and labwc
- Waybar, Wofi, Foot and Thunar desktop utilities
- GTK4 Zenova Control Center and GNOME Software application center
- open-source kernel and Mesa drivers where available, with software-rendering fallback enabled
- Btrfs or ext4 target; optional LUKS2 encryption is planned

## Repository map
- `config/`: live-build configuration, base and desktop package profiles, system defaults and branding
- `installer/`: read-only disk discovery and storage-plan implementation
- `docs/`: architecture, desktop, security, hardware, compatibility and installer requirements
- `scripts/`: validation and optional compatibility helpers
- `tests/`: installer safety tests
- `.github/workflows/`: CI image build and validation

## Build the development live image
Use a disposable Debian 13 x86-64 VM with at least 8 GB RAM and 40 GB free disk. Do not use a 4 GB target laptop as the image build host.

Install tools:
```bash
sudo apt update
sudo apt install live-build debootstrap squashfs-tools xorriso
```

From the repository root, use the checked-in live-build auto configuration:
```bash
sudo lb config
sudo lb build
```

This targets an **experimental live image**, not a final installable release. Test only in QEMU with disposable virtual disks. The GitHub Actions build is the canonical build check; it has not yet completed successfully.

## Installer safety
The current graphical installer is preview-only. It can enumerate disks and show a non-destructive plan; it cannot partition, format, encrypt, copy the OS or install a bootloader. Never test experimental partitioning against a physical disk. Future disk writes must revalidate stable disk identity and require explicit confirmation for every destructive operation.

## Compatibility
See [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md) for the optional Wine installer and Android runtime status.

## Milestones
See [docs/ROADMAP.md](docs/ROADMAP.md).

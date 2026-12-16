# Zenova OS

**A New Era of Computing.**

Zenova is an experimental, security-first Linux operating system for x86-64 laptops with 4 GB RAM or more. Integrated graphics are sufficient; a dedicated GPU is optional.

> **Development status:** pre-alpha. The `test-2` branch contains an experimental Debian 13 live image, a lightweight Wayland desktop, a Calamares graphical installer, and a GTK4 APT update manager. The installer and updater still require end-to-end VM validation before use on physical hardware.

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
- Calamares installer with manual partition selection
- GTK4 update manager using APT's configured signature-verified repositories
- open-source kernel and Mesa drivers where available, with software-rendering fallback enabled

## Repository map
- `config/`: live-build configuration, package profiles, Calamares settings, system defaults and branding
- `installer/`: read-only disk discovery and storage-plan diagnostics; Calamares performs installation
- `docs/`: architecture, desktop, security, hardware, compatibility and installer requirements
- `scripts/`: validation and optional compatibility helpers
- `tests/`: installer safety and update-delivery tests
- `.github/workflows/`: CI image build and validation

## Build the development live image
Use a disposable Debian 13 x86-64 VM with at least 8 GB RAM and 40 GB free disk. Do not use a 4 GB target laptop as the image build host.

Install tools:
```bash
sudo apt update
sudo apt install live-build debootstrap squashfs-tools xorriso
```

From the repository root:
```bash
sudo lb config
sudo lb build
```

This produces an experimental live image, not a production release. Test only in QEMU with disposable virtual disks. The installer and updater must pass the documented VM tests before physical-disk use.

## Installer safety
The graphical installer uses Calamares with manual partition selection. For Windows dual boot, shrink Windows from Windows Disk Management first, use only the unallocated space for Zenova, and reuse the existing EFI System Partition without formatting it. Automatic NTFS shrinking is not enabled in this test build.

## Updater scope
The GTK4 updater refreshes configured APT repositories, previews package upgrades, and installs only the reviewed upgrade set after explicit user approval. APT signature verification remains enabled. It does not yet configure a Zenova-specific public package archive; Zenova-branded package updates require that signed archive to be published and configured.

## Compatibility
See [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md) for the optional Wine installer and Android runtime status.

## Test plan
See [docs/TEST-2-INSTALLER-UPDATE-TESTING.md](docs/TEST-2-INSTALLER-UPDATE-TESTING.md).

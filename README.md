# Zenova OS

**A New Era of Computing.**

Zenova is an experimental Debian-based operating system for x86-64 laptops.
The current Test 2 development branch uses GNOME Shell and Mutter, with a
macOS-inspired desktop configuration.

> **Development status:** pre-alpha. The `test-2-copy` branch contains an
> experimental Debian 13 live image, GNOME desktop configuration, Calamares
> installer configuration, and a guarded APT update manager. Automated
> installation, dual-boot preservation, and updater acceptance tests are still
> required before physical-hardware use.

## Product goals

- Polished GNOME/Mutter desktop with a 4 GB RAM target profile.
- Guided installer that protects existing operating systems and user data.
- Linux applications through native packages and Flatpak.
- Optional Windows compatibility through Wine/Proton; not every application
  works.
- Optional Android runtime where hardware and kernel support permit.
- Signed updates, disk encryption, sandboxing, firewall defaults and Secure
  Boot where supported.

## Current platform

- Debian 13 (Trixie), amd64
- GNOME Shell, Mutter and GDM
- GNOME Control Center, Nautilus and GNOME Software
- Calamares graphical installer with manual partitioning
- Signed Shim/GRUB installation path for UEFI
- GTK4 APT update manager using signature-verified configured repositories
- Original Zenova wallpapers and GNOME dock/blur extensions

## Repository map

- `config/`: live-build configuration, package profiles, Calamares settings,
  system defaults and branding
- `installer/`: read-only disk discovery and installation-plan diagnostics
- `docs/`: architecture, desktop, security, hardware, compatibility and
  installer requirements
- `scripts/`: validation and optional compatibility helpers
- `tests/`: installer safety and update-delivery tests
- `.github/workflows/`: fast source validation and later acceptance stages

## Build the development live image

Use a disposable Debian 13 x86-64 VM with at least 8 GB RAM and 40 GB free
storage. Do not build on the user's installed Zenova laptop.

```bash
sudo apt update
sudo apt install live-build debootstrap squashfs-tools xorriso
sudo lb config
sudo lb build
```

This produces an experimental image, not a production release. Test only in
QEMU with disposable virtual disks.

## Installer safety

The installer uses manual partitioning and does not enable automatic Windows
partition shrinking. For dual boot, select only unallocated space for Zenova's
root partition. Reuse the existing FAT32 EFI System Partition at
`/boot/efi` with formatting disabled. Windows NTFS, MSR, Recovery, and
`EFI/Microsoft` files must remain untouched.

Zenova's signed GRUB image and its initial `grub.cfg` are kept together under
`EFI/Zenova`. Debian's current GRUB 2.12 searches beside the EFI image first
(`$fw_path/grub.cfg`) and uses its compiled `/EFI/debian` prefix only as a
fallback. Zenova registers a separate firmware entry labelled **Zenova** while
leaving the Windows EFI directory and removable-media fallback path alone.

## Updater scope

The GTK4 updater refreshes configured APT repositories, previews package
upgrades, and installs only the reviewed upgrade set after explicit approval.
APT signature verification remains enabled. A Zenova-specific signed package
archive and rollback/snapshot integration still require end-to-end acceptance.

## Test plan

See [docs/TEST-2-INSTALLER-UPDATE-TESTING.md](docs/TEST-2-INSTALLER-UPDATE-TESTING.md).

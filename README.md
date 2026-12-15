# Zenova OS

**A New Era of Computing.**

Zenova is an experimental, security-first Linux operating system for x86-64 laptops with 4 GB RAM or more. Integrated graphics are sufficient; a dedicated GPU is optional.

> **Development status:** pre-alpha. A Debian 13 development ISO has been built and the project owner has successfully booted it from USB in Live Mode. This confirms that the tested image boots; it does not mean every hardware feature, installer path, update path or application compatibility layer is validated. The repository contains an initial lightweight Wayland desktop baseline, a first Zenova Control Center and a non-destructive installer preview. It does not yet contain a production installer or a tested/released operating system.

## Product direction

The approved product requirements are recorded in [docs/PRODUCT-SPEC.md](docs/PRODUCT-SPEC.md). The custom desktop implementation plan is in [docs/DESKTOP-SHELL-ARCHITECTURE.md](docs/DESKTOP-SHELL-ARCHITECTURE.md).

- Original Zenova desktop with a macOS-inspired appearance and Windows-familiar usability.
- Guided, dual-boot-first installer designed to protect existing operating systems and user data.
- Linux applications through native packages, Flatpak and AppImage support.
- Optional Windows compatibility through Wine/Proton; not every application is compatible.
- Optional Android runtime where hardware and kernel support permit.
- User-notified updates, signed release metadata, disk encryption, sandboxing and firewall defaults.

## Initial platform

- Debian 13 (Trixie), amd64
- systemd, Wayland/XWayland and labwc
- Initial desktop baseline: Waybar, Wofi, Foot and Thunar
- GTK4 Zenova Control Center and GNOME Software application center
- Open-source kernel and Mesa drivers where available, with software-rendering fallback planned for validation
- Btrfs or ext4 target; optional LUKS2 encryption is planned

## Repository map

- `config/`: live-build configuration, base and desktop package profiles, system defaults and branding
- `installer/`: read-only disk discovery and storage-plan implementation
- `docs/`: product, desktop, architecture, security, hardware, compatibility and installer requirements
- `scripts/`: validation and optional compatibility helpers
- `tests/`: installer safety tests
- `.github/workflows/`: GitHub CI definitions
- `.gitlab-ci.yml`: GitLab CI build pipeline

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

This produces an **experimental live image**, not a final installable release. Test installer development only in QEMU with disposable virtual disks. A successful Live Mode boot is not proof that installation, updates or all hardware functions are ready.

## Installer safety

The current graphical installer is preview-only. It can enumerate disks and show a non-destructive plan; it cannot partition, format, encrypt, copy the OS or install a bootloader. Never test experimental partitioning against a physical disk. Future disk writes must revalidate stable disk identity and require explicit confirmation for every destructive operation.

## Compatibility

See [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md) for the optional Wine installer and Android runtime status.

## Roadmap

See [docs/ROADMAP.md](docs/ROADMAP.md) for implementation tasks and release gates. The planned signed update architecture and its current limitations are documented in [docs/UPDATE-SYSTEM.md](docs/UPDATE-SYSTEM.md).


## First-install setup

See [the first-install setup plan](docs/INSTALLER-SETUP.md) for account, password, time zone, network, hardware detection, final summary and runtime qualification milestones.

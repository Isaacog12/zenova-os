# Zenova OS

**A New Era of Computing.**

Zenova is an experimental, security-first Linux operating system for x86-64 laptops with 4 GB RAM or more. Integrated graphics are sufficient; a dedicated GPU is optional.

> **Development status:** pre-alpha. A Debian 13 development ISO has been built and the project owner has successfully booted it from USB in Live Mode. This confirms that the tested image boots; it does not mean every hardware feature, installer path, update path or application compatibility layer is validated. The repository contains a lightweight Wayland desktop, Zenova applications, a configured Calamares installer and an initial package-based updater. The installer, signed update repository and installed-system upgrade path are not yet runtime-qualified or production-ready. An earlier development image booted successfully, but the current source revision has not yet passed a complete build and ISO integrity qualification.

## Product direction

The approved product requirements are recorded in [docs/PRODUCT-SPEC.md](docs/PRODUCT-SPEC.md). The custom desktop implementation plan is in [docs/DESKTOP-SHELL-ARCHITECTURE.md](docs/DESKTOP-SHELL-ARCHITECTURE.md).

- Original Zenova desktop with a macOS-inspired appearance and Windows-familiar usability.
- Guided, dual-boot-first installer designed to protect existing operating systems and user data.
- Linux applications through native packages, Flatpak and AppImage support.
- Optional Windows compatibility through Wine/Proton; not every application is compatible.
- Optional Android runtime where hardware and kernel support permit.
- User-approved package updates through a signed APT repository (release signing and installed-system verification still pending), plus firewall and sandboxing foundations; disk encryption is planned.

## Initial platform

- Debian 13 (Trixie), amd64
- systemd, Wayland/XWayland and labwc
- Initial desktop baseline: Waybar, Wofi, Foot and Thunar
- GTK4 Zenova Control Center and GNOME Software application center
- Open-source kernel and Mesa drivers where available, with software-rendering fallback planned for validation
- Btrfs or ext4 target; optional LUKS2 encryption is planned

## Repository map

- `config/`: live-build configuration, base and desktop package profiles, system defaults and branding
- `installer/`: read-only disk discovery and storage-plan preview (not the Calamares disk-writing engine)
- `docs/`: product, desktop, architecture, security, hardware, compatibility and installer requirements
- `scripts/`: validation and optional compatibility helpers
- `packaging/` and `scripts/`: Zenova Debian package construction, signed APT archive generation and CI validation
- `tests/`: installer, desktop, security and update-delivery tests
- `.github/workflows/ci.yml`: GitHub Actions source validation and Debian package build; ISO build/release automation is still pending
- `.gitlab-ci.yml`: legacy configuration retained only for reference; GitHub `main` is the source of truth

## Build the development live image

Use a disposable Debian 13 x86-64 VM with at least 8 GB RAM and 40 GB free disk. Do not use a 4 GB target laptop as the image build host.

Install tools:

```bash
sudo apt update
sudo apt install live-build debootstrap squashfs-tools xorriso
```

GitHub Actions currently validates source and builds the Debian package; it does not yet produce a qualified ISO or publish the signed APT repository. Do not treat a local `lb build` as a release image until the signed update source, matching package and full ISO validation are integrated.

A successful Live Mode boot is not proof that installation, updates or all
hardware functions are ready. Test installer development only in QEMU with
disposable virtual disks.

## Installer safety

The live image configures Calamares as the actual disk installer and includes a separate read-only storage preview. The preview does not install an OS. Calamares has not yet been qualified against disposable virtual disks or physical hardware. Do not install onto a machine containing important data until the release qualification gates in the roadmap have passed.

## Compatibility

See [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md) for the optional Wine installer and Android runtime status.

## Roadmap

See [docs/ROADMAP.md](docs/ROADMAP.md) for implementation tasks and release gates. The planned signed update architecture and its current limitations are documented in [docs/UPDATE-SYSTEM.md](docs/UPDATE-SYSTEM.md).


## First-install setup

See [the first-install setup plan](docs/INSTALLER-SETUP.md) for account, password, time zone, network, hardware detection, final summary and runtime qualification milestones.

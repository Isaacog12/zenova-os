# Zenova OS

**A New Era of Computing.**

Zenova is an experimental Linux operating system for x86-64 laptops. The initial platform is Debian 13 (Trixie), with a 4 GiB RAM minimum target and integrated graphics support as a design goal.

> **Development status: pre-alpha.** An earlier development ISO was successfully booted in Live Mode by the project owner. That result does not qualify the current source revision, installer, updater, application compatibility layers or hardware support. The current source has not yet passed a complete GitLab build, ISO checksum and SquashFS integrity qualification.

## Product direction

The approved product requirements are recorded in [docs/PRODUCT-SPEC.md](docs/PRODUCT-SPEC.md), and the custom desktop architecture is in [docs/DESKTOP-SHELL-ARCHITECTURE.md](docs/DESKTOP-SHELL-ARCHITECTURE.md).

- Original Zenova desktop with a macOS-inspired visual language and Windows-familiar usability.
- Guided installer designed to protect existing operating systems and user data.
- Linux applications through native Debian packages, Flatpak and AppImage support.
- Optional Windows compatibility through Wine/Proton; compatibility is application-specific.
- Optional Android compatibility through Waydroid where kernel and hardware support permit.
- User-approved updates through a signed APT repository. Release publication and installed-system upgrade qualification remain pending.

## Initial platform

- Debian 13 (Trixie), amd64
- systemd, Wayland/XWayland and labwc
- Waybar, Wofi, Foot and Thunar desktop foundations
- GTK4 Zenova Control Center and GNOME Software application center
- Debian kernel and open-source Mesa drivers; hardware acceleration and software-rendering fallback still require qualification
- ext4, Btrfs and XFS installer options; LUKS2 encryption is not yet enabled in the installer

## Repository map

- `config/`: live-build configuration, package profiles, system defaults and branding
- `installer/`: read-only disk discovery and storage-plan preview; Calamares is the configured disk installer
- `docs/`: product, desktop, architecture, security, hardware, compatibility, installer and release requirements
- `scripts/`: build, package, validation and compatibility helpers
- `packaging/`: Debian package metadata
- `tests/`: installer, desktop, security, migration and update-delivery tests
- `.gitlab-ci.yml`: GitLab validation, Debian package build, ISO build/integrity checks and tag-based APT publishing
- `.github/workflows/`: retained GitHub workflow definitions; GitHub Actions is not the active test/build service for this project

## Repository and CI workflow

GitHub is the canonical source repository: `Isaacog12/zenova-os`. Development and fixes are committed to reviewed feature branches; `main` is not promoted until the source audit and review are complete.

GitLab is the external validation and build environment. Import the reviewed GitHub branch into GitLab only after the source-audit gate is reached. GitLab must test the exact commit SHA that was reviewed on GitHub. A successful pipeline on an older GitLab commit is not evidence for the current source.

The GitLab pipeline is expected to run shell and Python validation, desktop/security checks, Debian package construction, unit tests, live-build, package health checks, ISO checksum verification and a full SquashFS integrity test. Actual execution remains required; source configuration alone is not a passing build.

## Local development ISO build

Use a disposable Debian 13 x86-64 build host with at least 8 GiB RAM and at least 32 GiB free space on a filesystem that supports the device-node and mount operations required by live-build. A larger workspace is recommended. Do not use a 4 GiB target laptop as the build host.

Install the core tools:

```bash
sudo apt update
sudo apt install live-build debootstrap squashfs-tools xorriso gnupg python3 python3-yaml desktop-file-utils
```

The local entry point is `scripts/build-zenova-iso.sh`. Before running it, provide the public APT trust configuration through `ZENOVA_APT_PUBLIC_KEY_B64`, `ZENOVA_APT_SIGNING_FINGERPRINT` and `ZENOVA_APT_REPOSITORY_URL` environment variables. These values must match the intended public archive; do not commit private signing material. The script runs source, desktop, security and unit validation before building the Debian package, embeds the verified APT key/source, runs live-build preflight checks, builds the live image, validates the ISO and tests the embedded SquashFS filesystem. Run it only in a disposable build environment.

## Installer safety

Calamares is configured as the disk installer. The separate Zenova storage-plan preview is read-only and does not install an operating system. Calamares has not yet been qualified against disposable virtual disks or physical hardware.

Do not install a development image onto a machine containing important data until the UEFI/BIOS, partitioning, dual-boot, installed-system boot and recovery qualification gates in [docs/ROADMAP.md](docs/ROADMAP.md) have passed.

## Compatibility

See [docs/COMPATIBILITY.md](docs/COMPATIBILITY.md) for the current Linux, Windows and Android compatibility boundaries.

## Roadmap and release gates

See [docs/ROADMAP.md](docs/ROADMAP.md) for implementation tasks and release gates. The update architecture and remaining release work are documented in [docs/UPDATE-SYSTEM.md](docs/UPDATE-SYSTEM.md).

A feature is not complete merely because its files exist. It must pass the relevant automated tests and runtime checks. A release candidate must have a verified build, checksum, complete SquashFS test, VM boot/install results, security checks and documented hardware qualification.

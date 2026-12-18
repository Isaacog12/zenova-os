# Zenova OS

**A New Era of Computing.**

Zenova is an experimental Debian 13 (Trixie) operating system for x86-64
laptops. The active development branch is `test-2-copy`, built around
GNOME Shell and Mutter with original Zenova branding and a macOS-inspired
desktop direction.

> **Pre-alpha / build status:** the current audited GitHub branch head is
> `208d4c8549b47ae54ef131fc0bbb923504838666`. The last completed source
> validation is historical: it passed on commit
> `dabc781534cef4ef1944a98092241cb3bdc12253` with 17 security checks, 74
> installer checks and 36 unit tests. The current audit commits have not yet
> completed CI. GitLab still points at the older `dabc781…` commit, and
> GitHub run #380 for the audited head failed before any job steps started.
> No ISO has been produced or booted in QEMU.

## Current branch inventory

| Area | Current implementation | Evidence |
|---|---|---|
| Debian platform | Debian 13 Trixie, amd64 Live-build configuration | **PROVEN BY CI** — Live-build reported Trixie during configuration; ISO build has not completed |
| Desktop | GNOME Shell, Mutter, GDM, Wayland, GNOME settings and core apps | **PROVEN BY CI** — static desktop configuration validation only |
| Icon and cursor theme | Pinned WhiteSur theme/cursors, Zenova app artwork, WhiteSur GTK/GNOME defaults; Papirus removed | **PROVEN BY CI** — icon validator passed; not yet inspected in a built ISO |
| Guided installer | Zenova disk picker selects an unallocated free-space extent, validates disk/ESP state, prepares one new ext4 root partition, then hands off to Calamares | **PROVEN BY CI** — 74 static installer checks and unit tests passed; no QEMU disk-write test yet |
| Advanced installer | Separate Calamares configuration exposes manual partitioning | **PROVEN BY CI** — configuration checks only |
| Security baseline | AppArmor, firewalld, Debian security updates, signed APT verification and no automatic reboot | **PROVEN BY CI** — 17 static security checks passed |
| Update Manager | GTK4 APT update preview and guarded upgrade flow | **PROVEN BY CI** — source/unit checks only; no installed-VM update test |
| Zenova utilities | Control Centre, Launchpad, wallpaper service and update manager | **IN SOURCE** — runtime UI has not been tested from an ISO |
| Linux applications | Debian packages/APT and Flatpak integration | **IN SOURCE** — package configuration exists; no ISO runtime test |
| AppImage | FUSE support and compatibility library in the package profile | **IN SOURCE** — not runtime-tested |
| Windows applications | Optional Wine/Winetricks installation helper | **IN SOURCE** — optional; compatibility is application-specific |
| Android applications | Optional Waydroid installation helper | **IN SOURCE** — optional; hardware/kernel compatibility is not proven |
| ISO creation | Live-build configuration, package profiles, hooks and ISO audit scripts | **IN SOURCE** — current GitLab build has not reached `lb build` |
| QEMU boot/install | QEMU acceptance scripts and fixtures | **IN SOURCE** — no successful ISO boot or install acceptance result yet |

**Evidence labels:** “PROVEN BY CI” means the exact static checks or unit tests named in
the evidence column passed on the historical commit identified above. It does not mean the feature has been booted,
visually inspected, or exercised against real virtual disks. “IN SOURCE” means
the implementation/configuration exists in this branch but has not passed the
listed CI proof.

## Desktop

- GNOME Shell and Mutter provide the desktop and Wayland session.
- Dash to Dock is configured as a floating, autohiding dock with magnification.
- Blur My Shell and AppIndicator provide shell effects and tray compatibility.
- Nautilus is the file manager; GNOME Control Center and GNOME Software are included.
- Inter is the selected font; WhiteSur is the selected icon/cursor foundation.
- Original Zenova dawn/day/dusk/night wallpapers and the time-aware wallpaper
  service are included.

The finished macOS-equivalent shell is **not** complete. Custom menu bar,
Notification Centre, traffic-light window chrome, global menu coverage,
workspaces/overview polish and final visual acceptance remain unproven.

## Installer and disk safety

The normal installer path is the Zenova guided free-space picker. It displays
disks and unallocated extents, and its automatic path is restricted to
supported GPT disks with one existing FAT EFI System Partition and no mounted
partitions. It asks for explicit confirmation, revalidates the selected disk
and free extent, and is designed to create only one new ext4 root partition
inside the selected unallocated range. The existing EFI partition is reused
at `/boot/efi` and must not be formatted.

The **Advanced partitioning** action opens a separate Calamares configuration
with the manual partition editor. The guided path does not resize Windows
partitions. The complete installer has not yet passed QEMU runtime acceptance;
do not use it on a physical disk.

## Application compatibility

- Native Debian packages through APT.
- Flatpak through GNOME Software.
- AppImage support foundation using FUSE.
- Optional Wine/Winetricks for selected Windows applications.
- Optional Waydroid for Android applications where binder and graphics support
  are available.

Compatibility is best-effort. Windows drivers, anti-cheat, DRM, ARM-only APKs
and some other applications may not work.

## Build

Use a disposable Debian 13 x86-64 build VM. The repository's Live-build entry
point is `config/auto/config`; do not run bare `lb config` because that can
select the host Live-build default suite.

```bash
sudo apt update
sudo apt install live-build debootstrap squashfs-tools xorriso
sudo sh config/auto/config
sudo lb config --dump
sudo lb build
```

The first milestone is a successfully generated ISO. The next gate is booting
that exact ISO in QEMU and checking the live desktop and installer before any
physical-hardware installation.

## Repository map

- `config/`: Live-build configuration, package profiles, Calamares settings,
  system defaults, hooks and branding
- `installer/`: guided disk picker, storage validation and Calamares integration
- `docs/`: architecture, feature evidence, desktop, security, hardware and installer requirements
- `scripts/`: build validation, ISO audit and optional compatibility helpers
- `tests/`: storage, installer and updater tests
- `.github/workflows/`: source validation and QEMU acceptance workflows

## Documentation

- [Feature and evidence status](docs/FEATURE-STATUS.md)
- [Guided free-space installer](docs/GUIDED-FREE-SPACE-INSTALLER.md)
- [Desktop icon theme](docs/DESKTOP-ICON-THEME.md)
- [Build instructions](docs/BUILDING.md)
- [Installer and updater test plan](docs/TEST-2-INSTALLER-UPDATE-TESTING.md)

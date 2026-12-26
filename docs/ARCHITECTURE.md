# Zenova Architecture

## Desktop architecture decision — GNOME Shell + Mutter

**Selected architecture: Option A, GNOME Shell + Mutter with GNOME Shell extensions and Zenova-owned shell components.**

This replaces the previous labwc + Waybar + Wofi desktop. That stack was a lightweight Linux desktop, not a coherent macOS-class desktop shell. It is removed as an active runtime dependency.

### Why GNOME first

- Mutter supplies a mature compositor, Wayland session, workspaces, display handling, fractional-scaling foundations and window management.
- GNOME Shell provides a single integrated shell surface for the top panel, overview, notifications, quick settings and extension points.
- Debian Trixie provides maintained packages for GNOME Shell, Dash to Dock, Blur My Shell and AppIndicator support.
- Nautilus is the maintained GNOME file manager and can be themed and extended without retaining Thunar.
- GNOME is a lower-risk starting point than replacing the compositor and writing a complete shell, particularly for a Debian live image and laptop hardware.

This is a foundation decision, **not a claim that the current desktop already matches macOS**.

### Shell composition

- Compositor/window manager: Mutter.
- Desktop shell: GNOME Shell.
- Dock baseline: Dash to Dock, configured as a floating bottom dock with 64 px base icons, autohide and magnification enabled.
- Blur: Blur My Shell, with custom tuning after runtime testing.
- System indicator compatibility: AppIndicator extension.
- File manager: Nautilus.
- Settings and application installation: GNOME Control Center and GNOME Software.
- Typography: Inter.
- Open icon foundation: pinned WhiteSur icons and WhiteSur cursors, with original Zenova application artwork and Adwaita/hicolor as secondary fallback only.
- Theme: Zenova-owned GTK/GNOME Shell theme; no Apple assets or fonts.
- Wallpapers: original Zenova assets; existing time-aware wallpaper selection is retained and migrated to GNOME's wallpaper settings.

### Required Zenova-owned shell work

GNOME's stock top bar, overview, dock and quick settings are not the final visual target. Zenova must add and maintain custom GNOME Shell extensions/components for:
- 24 px translucent menu bar and app-name/menu integration.
- Custom Control Centre and Notification Centre styling/behaviour.
- Launchpad-style full-screen application grid with paging and search.
- Traffic-light window controls and matching titlebar treatment.
- Dock icon sizing, magnification, bounce, running indicators, Trash and drag reordering.
- Spotlight-style Super+Space search and macOS-like shortcut mapping.
- Unified light/dark appearance and responsive spacing.

GNOME does not provide a universal macOS-style global application menu for every GTK4/Wayland application. The global-menu bridge must be implemented and tested per supported application protocol; unsupported applications must be listed as a known gap rather than falsely described as complete.

### Performance policy

- Prefer hardware acceleration; detect and report software rendering.
- Respect 4 GB RAM devices with a reduced-effects profile.
- Enable smooth animations by default only where the GPU can sustain them.
- Do not promise 60 fps on hardware that cannot render it; measure frame pacing on the hardware matrix.
- Validate fractional scaling at 100%, 125%, 150% and 200% where supported by the display/GPU stack.

## Base platform

- Debian 13 (Trixie), amd64.
- systemd, live-build and GRUB.
- Wayland session on GNOME/Mutter; XWayland for legacy applications.
- APT and Flatpak for applications; fwupd for supported firmware.
- Btrfs is the intended installed root filesystem for snapshot-backed updates; installer and rollback support remain release blockers until tested.

## Update architecture

- Debian security updates remain limited to Debian security origins.
- Zenova-owned packages are versioned .deb packages from a signed Zenova APT repository.
- APT InRelease/Release signatures and package checksums are mandatory.
- Flathub is the application source for Flatpak apps; PackageKit/GNOME Software provides the frontend.
- Snapper/Btrfs snapshots must be created before OS transactions, and boot-time rollback must be proven before enabling unattended Zenova upgrades.
- No signing private key may be committed to this repository.

## Installer safety boundary

Zenova Setup (`usr/lib/zenova/installer/`) is the installer. `wizard.py` (GTK4, runs as the live user) shows the drives; `engine.py` (runs as root through `sudo -n`) does the work. The engine formats **only** the chosen partition as ext4 (or creates one in unallocated space), copies the live filesystem, creates the account, installs signed GRUB through `zenova-grub-install` into `EFI/Zenova` of the existing EFI partition (never formatted, never the removable fallback), then verifies that every other partition entry and every pre-existing EFI file is unchanged. Automatic Windows resizing is not implemented. No physical-disk installation is permitted until QEMU acceptance passes.

## Current known gaps

This document records the target architecture and the implementation boundary. The following are not yet proven at runtime:
- Custom Zenova GNOME shell extensions and final macOS-like visual acceptance.
- Global menu coverage for all applications.
- QEMU visual screenshots and measured animation frame pacing.
- USB boot directly into Zenova Setup with a hidden recovery menu.
- Full-screen first-run installer autostart and setup flow.
- QEMU runtime proof of guided unallocated-space partition creation and Windows/EFI byte-for-byte preservation.
- UEFI and legacy BIOS dual-boot installation.
- Secure Boot signing/enrollment.
- Signed Zenova APT repository publishing and key rotation.
- Btrfs snapshot creation, boot menu rollback and tested recovery.
- Software Update, Flatpak update and fwupd end-to-end acceptance tests.

No item above may be marked complete without attached test logs and screenshots from the matching commit.

# Zenova verification checklist

Single source of truth. A checkbox may be ticked only with reproducible evidence recorded under /evidence/. Untested items remain unchecked. Human-only tests use BLOCKED-HUMAN with instructions in /HUMAN_TESTS.md.

## Phase 1: Build and boot
- [ ] 1.1 ISO builds cleanly from a fresh clone with one documented command — BLOCKED-LOCAL-ENVIRONMENT: fresh clone/build cannot run in the available container (GitHub DNS unavailable; live-build toolchain absent). Static audit only. Evidence: `evidence/phase-1-local-environment-blocker.md` (tested source SHA `49dd8e4869f4b256a89d5db660f241491aaf313b`).
- [ ] 1.2 ISO checksum and strict SquashFS validation pass in CI — PENDING-CI: no current-main pipeline evidence; old GitLab pipeline is rejected. Source SHA awaiting CI: `49dd8e4869f4b256a89d5db660f241491aaf313b`.
- [ ] 1.3 GitLab pipeline builds and publishes the ISO and version-tagged packages — PENDING-CI: current-main pipeline/publication not verified. Source SHA awaiting CI: `49dd8e4869f4b256a89d5db660f241491aaf313b`.
- [ ] 1.4 ISO boots to desktop in QEMU (UEFI) with no errors in journal — BLOCKED-LOCAL-ENVIRONMENT: QEMU is not installed and no current-revision ISO can be built in this container. Evidence: `evidence/phase-1-local-environment-blocker.md` (tested source SHA `49dd8e4869f4b256a89d5db660f241491aaf313b`).
- [ ] 1.5 ISO boots in QEMU (legacy BIOS), or BIOS is explicitly documented as unsupported — BLOCKED-LOCAL-ENVIRONMENT: QEMU is not installed and no current-revision ISO can be built in this container. Evidence: `evidence/phase-1-local-environment-blocker.md` (tested source SHA `49dd8e4869f4b256a89d5db660f241491aaf313b`).
- [ ] 1.6 Automated VM boot test runs in CI and fails the build on failure — PENDING-CI: no current-main pipeline evidence; VM boot job must be demonstrated on the current SHA. Source SHA awaiting CI: `49dd8e4869f4b256a89d5db660f241491aaf313b`.

## Phase 2: Installer (highest risk)
- [ ] 2.1 Calamares installs to a blank virtual disk (UEFI) and the result boots
- [ ] 2.2 Install alongside a simulated Windows disk (NTFS + EFI + recovery partitions): Windows partitions and EFI entries are untouched, verified by before/after hash and partition table diff
- [ ] 2.3 Dual-boot menu shows both Zenova and Windows entries in the VM
- [ ] 2.4 Safe EFI fallback: failed or interrupted bootloader install leaves the existing boot path intact
- [ ] 2.5 Installer refuses destructive actions without explicit confirmation and shows exactly what will be erased
- [ ] 2.6 Installer recovery: interrupted install can be resumed or rolled back (tested by killing the VM mid-install)
- [ ] 2.7 Boot repair tool available from the live ISO
- [ ] 2.8 Windows launcher: extracted-ISO .exe installer that lets Windows users install Zenova (with backup warning and disk-space check)
- [ ] 2.9 Linux launcher: extracted-ISO installer script/app for existing Linux users
- [ ] 2.10 Disk encryption (LUKS) option in installer, boots and unlocks in VM

## Phase 3: Desktop shell
- [ ] 3.1 Top panel, dock, launcher and search stable for 30 min soak test in VM with no crashes
- [ ] 3.2 Dock magnification and auto-hide work
- [ ] 3.3 Running application indicators on dock
- [ ] 3.4 Visual workspace overview
- [ ] 3.5 Workspace switching and window snapping verified
- [ ] 3.6 Categories, favourites and recent apps persist across reboot
- [ ] 3.7 Settings and Control Center: every toggle actually changes system state (wifi, bluetooth, volume, brightness, DND, theme)
- [ ] 3.8 Dark/light mode and accent colours apply system-wide, including GTK and Qt apps
- [ ] 3.9 Notifications, Do Not Disturb and notification history
- [ ] 3.10 Five desktop wallpapers and two lock-screen images shipped, selectable in Settings
- [ ] 3.11 Lock screen works and unlocks with the user password
- [ ] 3.12 Accessibility: keyboard navigation for the shell, screen-reader labels, scalable text, high-contrast option
- [ ] 3.13 Responsive layout works at 1366x768, 1920x1080 and HiDPI

## Phase 4: App compatibility
- [ ] 4.1 Linux apps install and launch from the app manager (apt backend)
- [ ] 4.2 Terminal package installation works and is documented
- [ ] 4.3 Wine installed and configured; a real .exe (e.g. 7-Zip installer) installs and runs
- [ ] 4.4 Double-click .exe opens it through Wine with a progress/error UI
- [ ] 4.5 .msi support
- [ ] 4.6 Waydroid installed and configured; a real APK installs and runs
- [ ] 4.7 Double-click .apk installs it, with a GUI
- [ ] 4.8 AppImage support (double-click to run, optional integrate into launcher)
- [ ] 4.9 Unified app manager: one UI listing and launching Linux, Windows and Android apps, with install and uninstall
- [ ] 4.10 Installed Windows and Android apps appear in launcher and dock like native apps

## Phase 5: Updates and recovery
- [ ] 5.1 Signed APT repo builds and the signing key is verified on client
- [ ] 5.2 Installed VM (version N) updates to version N+1 successfully
- [ ] 5.3 Failed update leaves the system bootable
- [ ] 5.4 Rollback to previous version works (snapshot or equivalent)
- [ ] 5.5 Automatic update settings in Settings UI work

## Phase 6: Hardware and performance
- [ ] 6.1 Hardware detection installs the right drivers (AMD/Intel/NVIDIA GPU, Wi-Fi, Bluetooth firmware)
- [ ] 6.2 Audio, touchpad gestures, brightness keys, suspend/resume work (VM-testable parts verified; rest BLOCKED-HUMAN)
- [ ] 6.3 Boot time and idle RAM measured and recorded; optimizations applied, with before/after numbers
- [ ] 6.4 Power management (TLP or equivalent) configured
- [ ] 6.5 AMD laptop test plan written in /HUMAN_TESTS.md (BLOCKED-HUMAN)

## Phase 7: Security and quality
- [ ] 7.1 Firewall enabled by default; no unneeded open ports (verified with a scan in VM)
- [ ] 7.2 No default or hardcoded passwords; first-boot user setup
- [ ] 7.3 Automated test suite covers shell, installer logic, app manager, updater; runs in CI
- [ ] 7.4 Lint and static analysis clean
- [ ] 7.5 README, install guide, recovery guide and known-issues doc written

## Found while working
- [ ] F.1 Resolve the documented local-build prerequisite mismatch: README says configure public APT trust variables are mandatory, while docs/BUILDING.md's one-command build example omits them. Decide and document one reproducible fresh-clone build invocation.
- [ ] F.2 Verify build-time generated config/packages.chroot is intentional and that no CI/build logic incorrectly expects it to be checked in.

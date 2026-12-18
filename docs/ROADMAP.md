# Zenova Development Roadmap

This roadmap tracks the isolated development branch declared in `.zenova-ci.env`. A checked box means source
exists; it does not mean a runtime or release test passed. Visual and disk
safety requirements require recorded QEMU evidence.

## M0 — Platform and build foundation
- [x] Debian 13 live-build foundation
- [x] New development branch isolated from main and test-2
- [x] GitHub Actions and GitLab branch isolation driven by the central CI configuration
- [x] Architecture decision: GNOME Shell + Mutter
- [x] Remove labwc/Waybar/Wofi as active desktop packages and startup configuration
- [x] Install pinned Dash2Dock Animated extension source with SHA-256 verification
- [ ] CI validation completes on a runner
- [ ] Reproducible development ISO build
- [ ] QEMU/OVMF boot test and screenshots

## M1 — Zenova macOS-class desktop
- [x] GNOME Shell + Mutter base packages
- [x] Inter font and pinned WhiteSur icon/cursor theme baseline
- [x] GNOME dconf profile and left-side window-button layout
- [x] Dash2Dock Animated baseline with 64 px icons, hover magnification, launch animation and Trash setting
- [x] Preserve original time-aware wallpaper service, migrated to GNOME settings
- [ ] 24 px translucent menu bar with focused application and global-menu bridge
- [ ] Custom Launchpad with full-screen paging, search and transitions
- [ ] Custom Control Centre and Notification Centre styling/behaviour
- [ ] Verified traffic-light window chrome, hover glyphs and window transitions
- [ ] Finder-style Nautilus layout and iconography
- [ ] Mission Control, Spotlight and Super-key shortcut mapping
- [ ] Auto light/dark theme and fractional-scaling matrix
- [ ] QEMU screenshots for every required desktop surface
- [ ] Measured animation frame pacing on representative hardware

## M2 — USB boot and setup experience
- [ ] Single default USB boot entry, quiet Zenova splash and hidden recovery menu
- [ ] Live autologin isolated to installer media only
- [ ] Full-screen branded Setup Assistant
- [ ] Language, keyboard, Wi-Fi, disk, account, progress and restart screens
- [ ] Installer first-run account creation and post-install welcome flow

## M3 — Safe dual-boot installer
- [x] Calamares framework and branding files retained
- [x] Read-only disk inventory and plan preview retained
- [x] Zenova guided free-space picker source for the 500 GB / Windows 200 GB test fixture
- [x] Partition transaction helper with disk/partition identity and free-extent revalidation
- [x] Create one Zenova ext4 root partition only inside the selected unallocated extent
- [ ] Windows NTFS partition hash unchanged after install
- [ ] Reuse EFI System Partition without formatting
- [ ] UEFI and legacy BIOS dual-boot entries verified
- [ ] BitLocker, Fast Startup/hibernation and low-space warnings
- [ ] Secure Boot signed shim or clear unsupported-state guidance
- [ ] QEMU install and reboot test with retained logs/screenshots

**Safety status:** the guided Python helper is a real partition writer: it
creates a new partition only in the selected free extent and formats only that
new root partition. Calamares then performs OS deployment and bootloader
installation. Static validators and mocked unit tests passed on commit
`dabc781534cef4ef1944a98092241cb3bdc12253`; they do not prove the transaction
against a real virtual disk. QEMU install, EFI/NTFS preservation and installed
boot remain release gates. Do not test against a physical disk.

## M4 — Software Update and App Store
- [ ] Zenova signed APT repository and release publishing CI
- [ ] Zenova-owned versioned .deb packages
- [ ] Public signing key included; private key only in CI secrets
- [ ] Debian security-only unattended upgrades retained
- [ ] Btrfs root, Snapper snapshots and tested boot-time rollback
- [ ] Software Update panel with stable/beta channels and restart scheduling
- [ ] GNOME Software/PackageKit + Flathub install and update acceptance
- [ ] Flatpak background-update preference and dock update badge
- [ ] fwupd firmware updates in the same panel
- [ ] QEMU older-to-newer upgrade and rollback tests

## M5 — Release qualification
- [ ] UEFI and BIOS VM matrix
- [ ] Hardware matrix for Intel, AMD, NVIDIA and software rendering
- [ ] Windows byte-preservation proof
- [ ] Recovery and interrupted-update tests
- [ ] Security review, SBOM and vulnerability scan
- [ ] Signed ISO, checksums and reproducible release

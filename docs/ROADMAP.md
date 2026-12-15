# Zenova Development Roadmap

## M0 — Repository and build foundation
- [x] Initial architecture, security, hardware and installer specifications
- [x] Minimal Debian live-build configuration
- [ ] First CI image build succeeds
- [ ] Boot test in QEMU documented

## M1 — Usable live desktop
- [ ] Select lightweight compositor and panel
- [ ] Zenova theme, launcher, settings and system tray
- [ ] Keyboard, touchpad, display and network usability
- [ ] 4 GB memory profile tested

## M2 — Safe installer
- [ ] Hardware and disk inventory
- [ ] Read-only partition plan preview
- [ ] Dual boot alongside Windows
- [ ] Manual partitioning and unallocated-space installation
- [ ] LUKS2 encryption
- [ ] Explicit destructive confirmations
- [ ] UEFI bootloader recovery

## M3 — Security and updates
- [ ] Signed Zenova repository metadata
- [ ] Signed release manifests
- [ ] AppArmor profiles and firewall defaults
- [ ] Secure Boot signing/key enrollment plan
- [ ] SBOM and dependency scanning

## M4 — Applications and compatibility
- [ ] Native package-manager front-end
- [ ] Flatpak integration and permission UI
- [ ] Wine/Proton opt-in
- [ ] Android runtime opt-in and hardware gating

## M5 — Release qualification
- [ ] Hardware test matrix
- [ ] Upgrade and rollback tests
- [ ] Installer data-preservation tests
- [ ] Independent security review
- [ ] Reproducible release build and checksums

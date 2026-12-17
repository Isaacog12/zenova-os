# Zenova Development Roadmap

Status reflects source code committed to the `test-2` development branch; it
does not imply a successful build or runtime test. CI and QEMU validation
remain release gates.

## M0 — Repository and build foundation
- [x] Initial architecture, security, hardware and installer specifications
- [x] Debian 13 live-build configuration and package profiles
- [ ] GitHub-hosted validation runner starts (recent attempts ended before job steps)
- [ ] test-2 validation suite passes
- [ ] First manually approved ISO build succeeds
- [ ] Boot test in QEMU documented

## M1 — Usable live desktop
- [x] Select lightweight Wayland compositor and panel (labwc + Waybar)
- [x] Launcher, terminal, file manager, notification daemon and session defaults
- [x] Zenova dark theme baseline and SVG application icon
- [x] Zenova Control Center first GTK4 implementation
- [ ] Login/session lifecycle validated in QEMU
- [ ] Keyboard, touchpad, display, audio, network and Bluetooth tested
- [ ] 4 GB memory profile measured and tuned
- [ ] Software-rendering fallback validated on real hardware

## M2 — Safe installer
- [x] Read-only hardware and whole-disk inventory implementation
- [x] Non-destructive storage-plan preview implementation
- [x] Calamares packages, manual partitioning configuration and launcher included
- [x] Unit tests written for mounted/read-only/small-disk refusal and erase acknowledgement
- [ ] CI test run succeeds
- [ ] Calamares installation validated in QEMU
- [ ] Dual boot alongside Windows validated in QEMU
- [ ] Transaction and data-preservation behavior reviewed
- [ ] LUKS2 encryption
- [ ] Explicit per-operation destructive confirmations
- [ ] UEFI bootloader installation and recovery

**Important:** Calamares is configured as the graphical installer but has not
passed end-to-end QEMU validation. The separate Python storage planner is
preview-only; it cannot partition, format, encrypt, copy the operating system
or install a bootloader.

## M3 — Security and updates
- [x] AppArmor enabled in live and installed-system boot parameters
- [x] AppArmor service enabled for installed systems
- [x] Conservative sysctl hardening defaults
- [x] Firewalld service enabled by the image hook
- [x] Public firewall zone drops unsolicited inbound traffic by default
- [x] Security design and installer safety invariants documented
- [ ] Verify AppArmor enforcement and firewall behavior in a booted image
- [ ] Zenova signed update repository and metadata
- [ ] Signed release manifests and key rotation/recovery plan
- [ ] AppArmor profiles for Zenova-owned services
- [ ] Secure Boot signing/key enrollment and recovery tests
- [ ] SBOM, vulnerability scanning and dependency review

## M4 — Applications and compatibility
- [x] GNOME Software package center with Debian and Flatpak plugins included
- [x] Optional Wine/Winetricks installation script
- [ ] Configure and verify a default Flatpak remote
- [ ] AppImage integration and FUSE compatibility tests
- [ ] Wine installer and representative Windows app tests
- [ ] Proton/Steam opt-in and GPU support tests
- [x] Optional Waydroid installation script using Debian Trixie backports, binder check and low-memory warning
- [ ] Android runtime boot and APK compatibility tests

## M5 — Release qualification
- [ ] Hardware test matrix across Intel, AMD, NVIDIA and software rendering
- [ ] Upgrade, rollback and recovery tests
- [ ] Installer data-preservation tests using disposable virtual disks
- [ ] Independent security review
- [ ] Reproducible release build, checksums and signed artifacts
- [ ] Alpha, Beta and Stable release criteria met

# Zenova Development Roadmap

Repository workflow and merge gates: see [REPOSITORY-AND-DEVELOPMENT.md](REPOSITORY-AND-DEVELOPMENT.md).

Status labels: **[MISSING]** means the feature, implementation, configuration or required automation is not complete. **[AWAITING RESULT]** means the implementation exists and needs a test result; if the test requires a physical laptop/USB, the project owner must perform it. **[SOURCE ONLY]** means code exists but has not been runtime-qualified. A checked source-code item does not imply successful operation. CI, VM, Live Mode, installed-system and hardware validation remain separate gates.

## M0 — Repository and build foundation
- [x] Initial architecture, security, hardware and installer specifications
- [x] Debian 13 live-build configuration and package profiles
- [x] Development ISO built and booted by the project owner in USB Live Mode
- [ ] Repeatable CI build and checksum verification for the current main branch
- [ ] Boot test in QEMU documented

## M1 — Existing lightweight desktop baseline
- [x] Lightweight Wayland compositor and initial panel (labwc + Waybar)
- [x] Initial launcher, terminal, file manager, notification daemon and session defaults
- [x] Zenova dark theme baseline and SVG application icon
- [x] Zenova Control Center first GTK4 implementation
- [x] Initial first-run desktop wizard for language, keyboard, theme, accent and reduced-motion preferences; account creation, hardware tuning and full locale application remain pending
- [ ] Login/session lifecycle validated in QEMU
- [ ] [AWAITING RESULT — manual laptop test] Keyboard, touchpad, display, audio, network and Bluetooth tested
- [ ] 4 GB memory profile measured and tuned
- [ ] [AWAITING RESULT — manual laptop test] Software-rendering fallback validated on real hardware

## M1.5 — Custom Zenova Desktop Experience
Approved requirements: see [PRODUCT-SPEC.md](PRODUCT-SPEC.md) and [DESKTOP-SHELL-ARCHITECTURE.md](DESKTOP-SHELL-ARCHITECTURE.md). Testing gates: [DESKTOP-TEST-PLAN.md](DESKTOP-TEST-PLAN.md).

### First implementation pass
- [x] Add GTK4 Layer Shell runtime and introspection package to the desktop package profile
- [x] Configure the initial Zenova top menu bar with launcher, workspaces, clock and system indicators
- [x] Add a native GTK4 Wayland dock prototype with pinned application launchers and pointer-hover magnification
- [x] Start the dock from the user session without elevated privileges
- [x] Override labwc's default desktop left-click menu binding; keep the desktop context menu on right-click
- [x] Add a searchable GTK4 application-grid launcher prototype and connect it to the menu bar, dock and keyboard shortcut
- [x] Add automated static checks for desktop dependencies, configuration syntax and pointer bindings
- [ ] Run desktop validation successfully in GitLab CI for the current main commit
- [ ] [AWAITING RESULT — manual Live USB/laptop test] Boot and interactively test the dock, launcher, taskbar, workspace switcher, notification history and top panel in Live Mode
- [ ] [AWAITING RESULT — manual screen-size test] Test Control Center at compact, standard and high-DPI screen sizes

### Remaining desktop work
- [x] Add versioned per-user preference storage with validated values and atomic writes
- [x] Add system defaults separate from user preferences so package updates do not overwrite user settings
- [x] Add Control Center options for dock position, icon size and pointer magnification
- [x] Make the dock read saved position, size and magnification preferences at startup
- [x] Add dock auto-hide with an edge-reveal strip
- [x] Add per-icon running-app dots using best-effort process detection; Waybar taskbar remains authoritative
- [x] Add schema v1-to-v3 preference migration; migration test coverage added
- [x] Add running-app taskbar indicators and activate/close actions to the top panel; [ ] add per-icon dock indicators
- [x] Add launcher categories, favorites and recent applications
- [x] Add versioned user preferences and atomic persistence foundation
- [x] Add explicit schema migration routines and migration tests
- [x] Add initial notification and Do Not Disturb controls; [ ] add audio, network, Bluetooth and brightness quick toggles
- [x] Add a notification history centre using Mako's history buffer, refresh and restore actions
- [x] Add four named workspaces, switching and window-send shortcuts through labwc
- [x] Add a compact graphical workspace quick-switcher using the configured Super+1–4 shortcuts
- [ ] Add a full workspace overview with live window previews and active-space state
- [ ] Add Finder-style file manager presentation with alternate Explorer-style layout
- [x] Add an image-based Wayland lock-screen launcher with two selectable bundled lock-screen backgrounds (source only; runtime test pending)
- [x] Add a Wayland wlgreet login greeter and automatic graphical Live Welcome screen (source only; runtime boot test pending)
- [x] Add a themed graphical power menu for lock, logout, suspend, hibernate, restart and shutdown (source only; hardware/runtime test pending)
- [x] Add saved theme, accent, wallpaper and reduced-motion preferences
- [x] Add five bundled desktop backgrounds and two separate lock-screen backgrounds
- [x] Add an Appearance gallery with previews, persistent selection and custom image selection (source only; runtime test pending)
- [x] Add system/dark/light colour-scheme selection and apply GTK colour-scheme preferences
- [x] Add high-contrast and text-scale preferences with GTK styling and desktop text-scaling settings
- [ ] Qualify high-contrast styling across every third-party application and toolkit
- [ ] Keep the existing session selectable until the custom shell is validated

## M2 — Safe installer
Testing gates: [INSTALLER-TEST-PLAN.md](INSTALLER-TEST-PLAN.md) and [INSTALLER-ARCHITECTURE.md](INSTALLER-ARCHITECTURE.md).
- [x] Read-only hardware and whole-disk inventory implementation
- [x] Non-destructive storage-plan preview implementation (kept as a separate utility)
- [x] Unit tests written for mounted/read-only/small-disk refusal and erase acknowledgement
- [x] First-install setup foundation: account/password validation, IANA time-zone validation, read-only network and hardware inventory, password-free setup summary
- [x] GTK4 guided setup preview with account, time-zone, network, hardware and final-summary pages
- [x] Integrate Debian Trixie's Calamares 3.3 installer package and Zenova branding
- [x] Configure guided locale, keyboard, storage, account, summary, progress and completion pages
- [x] Configure disk selection, partition selection, alongside/replace/erase/manual modes through Calamares
- [x] Require an explicit partitioning choice, show the planned operations and require a final pre-install confirmation
- [x] Configure live SquashFS deployment to the selected target root
- [x] Configure GRUB installation for UEFI and legacy BIOS, plus OS-prober for other operating systems
- [x] Configure completion screen with a user-selected reboot action
- [x] Keep the existing read-only storage preview available separately from the real installer
- [x] Add a Zenova live Recovery Center that excludes the live USB and mounts supported data partitions read-only
- [ ] Add encrypted-volume recovery, filesystem repair, bootloader repair and guided data-backup workflows
- [ ] Implement a Debian-aware UEFI fallback loader that creates `/EFI/BOOT/BOOTX64.EFI` only when absent, preserves an existing fallback loader and supplies the correct GRUB configuration
- [ ] Verify the Calamares configuration against the installed Debian 13 package in CI
- [ ] Build the ISO with Calamares and boot the live environment in QEMU
- [ ] Run automated disposable-disk installs for UEFI and BIOS
- [ ] Test alongside Windows, existing EFI System Partition reuse and NTFS shrink behavior
- [ ] Test manual partitioning, formatting confirmation and untouched data partitions
- [ ] Verify account creation, password application, time zone, locale and installed network behavior
- [ ] Verify GRUB menu, Windows detection, reboot into installed Zenova and recovery boot
- [ ] Add Windows `.exe` and Linux host launchers for the extracted-ISO guided setup path, including checksum verification and safe reboot handoff
- [ ] Add Wi-Fi selection and secure in-memory credential handoff if live network setup is not sufficient
- [ ] Add documented recovery and repair environment
- [ ] LUKS2 encryption and recovery-key flow (not enabled in this installer profile)
- [ ] Secure Boot signing and enrollment
- [ ] [AWAITING RESULT — manual laptop/USB test] Physical laptop/USB Live Mode, install and dual-boot qualification

**Important:** the Calamares installer is now configured in source, but it has not been run against a real disk or boot-tested in the current ISO. The separate Zenova storage-plan preview remains read-only. Do not use this development ISO to install onto a machine containing important data until QEMU and physical-device qualification is complete.

## M3 — Security, updates and recovery
- [x] AppArmor enabled in the live boot command line
- [x] Conservative sysctl hardening defaults
- [x] Firewalld service enabled by the image hook with public-zone default and no inbound services configured
- [x] APT authentication hardening; reject unauthenticated and insecure repositories
- [x] Security updates download automatically for review; unattended installation remains disabled for explicit user approval
- [x] Add Zenova Security Center read-only status dashboard with AppArmor, firewall, auditd, USBGuard, Secure Boot and Flatpak permission visibility (source only; not runtime tested)
- [x] Add auditd rules for identity, privilege, package and software-trust changes; enable auditd at boot (source only; not runtime tested)
- [x] Include USBGuard tooling but leave its daemon disabled until safe allow-list and recovery workflows are qualified
- [x] Document defense-in-depth architecture, threat model, USB qualification and security test plan
- [ ] Verify AppArmor enforcement and firewall behavior in a booted image
- [ ] Verify APT rejects unsigned/tampered repositories and test update-consent flow
- [x] Add an initial GTK update manager that refreshes APT metadata, previews upgrade candidates and requires an explicit Install click plus administrator authorization
- [x] Add initial Debian packaging metadata and a script for the Zenova desktop components
- [ ] Verify Zenova package build and contents in CI
- [x] Add a cached-APT background update check and desktop notification timer (not runtime tested)
- [x] Add a fail-closed signed APT repository metadata builder that requires an encrypted external private key and approved fingerprint
- [x] Add a GitLab tag-based Pages job for signed APT repository publishing (source implemented; activation requires protected variables and Pages setup)
- [ ] Enable GitLab Pages, confirm its public URL and allow anonymous APT archive access
- [ ] Generate/protect the production signing key; complete expiry, rotation, revocation and recovery procedures
- [ ] Publish and verify the first signed Zenova APT release from a protected GitLab tag
- [ ] Embed the verified public key and signed-by source in an ISO and verify package discovery from an installed system
- [ ] Add stable/beta channels and signed Zenova release manifests
- [ ] Add release notes, graphical scheduling and per-package selection
- [ ] Test failed-update recovery, rollback and major-version migration
- [ ] Preserve user settings, themes and data through supported upgrades
- [x] Versioned configuration schemas and migration tests (desktop preferences v1 to v3)
- [ ] Failed-update recovery and rollback tests
- [ ] AppArmor profiles for Zenova-owned services and enforce-mode regression tests
- [ ] Secure Boot signing/key enrollment and recovery tests
- [ ] USBGuard policy manager, allow-list enrollment and device compatibility qualification (must not lock out keyboards, mice or network adapters)
- [ ] Interactive Flatpak permission management UI; current Security Center only displays declared permissions
- [ ] Complete polkit policy audit and standard-user privilege tests
- [ ] SBOM, vulnerability scanning, secret scanning and dependency review
- [ ] Independent security review and penetration testing

### Update delivery boundary

- [x] Expand the Debian desktop package to include Zenova-owned user-space
  modules, helpers, launchers, user units, wallpapers, icons, first-run entry
  point and provisioned APT trust configuration.
- [x] Add a fingerprint-checked public-key/source bootstrap for ISO builds.
- [x] Add GitLab Pages tag-release publishing for signed APT metadata.
- [ ] Run the updated package build and update-delivery tests successfully in
  GitLab CI.
- [ ] Provision GitLab Pages and the production signing variables.
- [ ] Publish the first signed package and verify it upgrades an installed OS.
- [x] Add a narrow versioned, backup-first migration for the power-menu
  Waybar/labwc settings so the new power control can reach existing users.
- [ ] Expand safe user-config migrations to all future Waybar, labwc, Wofi and
  session defaults without overwriting personal edits.
- [ ] Design and test a separate kernel, bootloader, installer and major-release
  migration channel; these are not ordinary desktop-package updates.

## M4 — Applications and compatibility
- [x] Include GNOME Software with Debian and Flatpak plugins for Linux app install/update/removal
- [x] Add a user-confirmed Wine install and EXE/MSI installer/launch helper (source only; not runtime tested)
- [x] Add a per-user Wine prefix path and Winetricks package installation option
- [ ] Verify Flatpak remote setup and Flathub application lifecycle
- [ ] Add AppImage integration and FUSE compatibility tests
- [ ] Add a tested Windows application compatibility database and labels
- [ ] [AWAITING RESULT — application compatibility test on target hardware] Test common Windows apps across graphics, audio, networking, updates and uninstall
- [ ] Add optional Waydroid installation from a verified supported source
- [ ] Add a guided APK install interface and Android launcher integration; the current Waydroid helper alone does not provide a complete APK user workflow
- [ ] Add binder/GPU/memory hardware compatibility checks for Waydroid
- [ ] [AWAITING RESULT — Android runtime/device test] Test Android runtime boot and representative APKs
- [ ] Add Proton/Steam opt-in and GPU support tests
- [ ] Add Chrome only through an official supported distribution channel

## M4.5 — Performance and efficiency
- [x] Add boot-time, idle-memory, active-service and critical-chain diagnostics
- [x] Add process-start latency benchmark tool (not full GUI-ready timing)
- [x] Document controlled 4/8/16 GiB VM performance matrix
- [x] Add initial zram policy for memory pressure (benchmark before release)
- [ ] [AWAITING RESULT — VM benchmark] Measure clean boot times and five-minute idle memory on reference VM
- [ ] [AWAITING RESULT — controlled VM performance test] Test 4 GiB, 8 GiB and 16 GiB profiles with identical workloads
- [ ] [AWAITING RESULT — VM/desktop benchmark] Measure GUI-ready app launch latency and desktop rendering
- [ ] [AWAITING RESULT — manual laptop test] Measure battery life on physical laptops
- [ ] Review optional services based on dependency analysis
- [ ] Tune compositor and app startup based on measured bottlenecks

## M5 — Release qualification
- [ ] [AWAITING RESULT — manual hardware qualification] Hardware test matrix across Intel, AMD, NVIDIA and software rendering
- [ ] 4 GB RAM performance and responsiveness measurements
- [ ] Upgrade, rollback and recovery tests
- [ ] Installer data-preservation tests using disposable virtual disks
- [ ] Independent security review
- [ ] Reproducible release build, checksums and signed artifacts
- [ ] Alpha, Beta and Stable release criteria met


## Status classification — 2026-12-15

### MISSING (implementation or release infrastructure still required)
- [MISSING] Complete desktop shell features still listed above, including full workspace overview, Finder/Explorer layouts, audio/network/Bluetooth/brightness quick toggles, and runtime qualification of the new graphical login, lock and Live Welcome screens.
- [MISSING] Complete installer recovery/repair workflows, encrypted-volume recovery and Wi-Fi credential handoff where required.
- [MISSING] Production update activation: GitLab Pages URL, generated signing key, protected CI variables, first signed release and installed-system verification.
- [MISSING] Atomic update/rollback implementation and major-version migration workflow; the existing-user configuration migration currently covers only the power-menu additions.
- [MISSING] Secure Boot signing/enrollment, TPM integration and LUKS2 installer/recovery integration.
- [MISSING] Complete application isolation, custom AppArmor profiles, USBGuard enrollment/recovery and Android/Waydroid integration.
- [MISSING] AppImage integration, compatibility database, Proton/Steam integration and remaining application-store features.
- [MISSING] Public release website/documentation portal, release channels, release checklist and user feedback/bug-reporting process.
- [AWAITING RESULT] GitLab ISO build now uses the 50 GB medium runner with disk, private-mount, chroot package-health and final SquashFS integrity gates; actual current-main execution remains unverified.

### AWAITING RESULT (implementation exists; evidence still required)
- [AWAITING RESULT] Current main-branch validation workflow and Debian package build tests, including the wallpaper gallery and lock-screen package.
- [AWAITING RESULT] Successful current-branch ISO build, checksum verification and package-registry upload.
- [AWAITING RESULT] QEMU boot, desktop session, installer and disposable-disk installation tests.
- [AWAITING RESULT] Physical laptop/USB boot, input devices, display, sound, Wi-Fi, Bluetooth, suspend/resume, battery and dual-boot tests.
- [AWAITING RESULT] Windows/Android/Linux application runtime and compatibility tests where the corresponding integration is implemented.
- [AWAITING RESULT] Security enforcement, update consent, signed repository rejection, recovery and rollback tests.
- [AWAITING RESULT] 4/8/16 GiB performance benchmarks and real-laptop battery measurements.

A physical-laptop item must remain **AWAITING RESULT** until the owner has access to a test laptop and supplies the result. It must not be called missing merely because no laptop test has happened. Conversely, a feature with no implementation remains **MISSING** and must not be sent to the owner for manual testing.

# Feature and evidence status — test-2-copy

This inventory is reconciled against branch commit
`dabc781534cef4ef1944a98092241cb3bdc12253` (18 December 2026).

## Meaning of the labels

- **IN SOURCE** — implementation, package manifest, script or configuration
  exists in the repository. It has not necessarily run successfully.
- **PROVEN BY CI** — the named CI configuration check or unit test passed.
  This label is limited to the scope of that check; it is not proof of a
  working booted desktop, successful disk write or installed OS.

## Inventory

| Feature | Status | Evidence and limits |
|---|---|---|
| Debian 13 Trixie amd64 image configuration | **PROVEN BY CI** | The build log reports `debian/trixie/amd64`; the build then failed in a separate verification check. No ISO was created. |
| GNOME Shell, Mutter, GDM and Wayland foundation | **PROVEN BY CI** | Static desktop validator passed. No visual/runtime acceptance. |
| Dash to Dock, Blur My Shell and AppIndicator configuration | **IN SOURCE** | Desktop package/configuration is present; not verified in a booted ISO. |
| WhiteSur icon theme and WhiteSur cursors | **PROVEN BY CI** | Pinned installer, GTK/GNOME defaults, hook wiring and Papirus-removal checks passed. Actual ISO artwork audit has not run because no ISO exists. |
| Original Zenova icons and wallpapers | **IN SOURCE** | Assets and generation/configuration scripts are present; not visually accepted in QEMU. |
| Zenova Control Centre | **IN SOURCE** | Application source and desktop entry are present; UI runtime not tested. |
| Searchable Zenova Launchpad | **IN SOURCE** | Application source, launcher and desktop entry are present; UI runtime not tested. |
| Time-aware wallpaper service | **IN SOURCE** | Service and autostart configuration are present; runtime behaviour not tested. |
| GTK4 APT Update Manager | **PROVEN BY CI** | Static/unit checks passed for guarded APT upgrade logic; no installed-VM update transaction tested. |
| Guided free-space disk picker | **PROVEN BY CI** | Static installer validator and unit tests passed; no QEMU disk-write acceptance yet. |
| Storage helper and root-only ext4 formatting guard | **PROVEN BY CI** | Unit tests cover stale extents, overlaps, changed partition metadata, EFI capacity and formatting target; not runtime disk proof. |
| Calamares custom partition job and EFI handoff | **PROVEN BY CI** | 74 static Calamares/UEFI/free-space checks passed; no completed installation. |
| Advanced manual partitioning | **PROVEN BY CI** | Static configuration checks confirm the separate Advanced configuration retains the manual partition step. |
| AppArmor and firewalld baseline | **PROVEN BY CI** | Security validator passed 17 checks, including enabled services and default DROP policy. Runtime enforcement not tested. |
| Debian security-only unattended updates | **PROVEN BY CI** | Static security checks passed; no long-running installed-system update test. |
| APT and Flatpak application paths | **IN SOURCE** | Package profile and GNOME Software plugin configuration exist; runtime installation not tested. |
| AppImage support foundation | **IN SOURCE** | FUSE and compatibility packages are in the package profile; AppImage execution not tested. |
| Optional Wine/Winetricks support | **IN SOURCE** | Installation helper exists; application compatibility not tested. |
| Optional Waydroid support | **IN SOURCE** | Installation helper exists; binder, graphics and APK compatibility not tested. |
| Signed UEFI boot packages and Zenova GRUB wrapper | **PROVEN BY CI** | Package/configuration and static source checks passed; Secure Boot boot/install not runtime-proven. |
| ISO generation | **IN SOURCE** | Live-build configuration and build pipeline exist; latest build stopped before `lb build`. |
| QEMU boot and installed-disk acceptance | **IN SOURCE** | Acceptance scripts and fixtures exist; no successful ISO boot or installed-system boot has been recorded. |

## Latest CI evidence

Pipeline: [GitLab pipeline 3220316226](https://gitlab.com/tifebot/zenova-os/-/pipelines/3220316226)

- Commit: `dabc781534cef4ef1944a98092241cb3bdc12253`
- `lint-and-validate`: passed.
- Security validator: 17 checks, 0 failures.
- Installer validator: 74 checks passed.
- WhiteSur icon validator: passed.
- Python unit tests: 36 passed.
- `build-iso`: failed during generated-configuration verification.
- `lb build`: was not reached.
- ISO artifact: not produced.
- QEMU boot: not run.

The next milestone is deliberately narrow: fix the configuration verification,
produce the first ISO, then boot that exact ISO in QEMU. No feature expansion
is in scope before those gates pass.

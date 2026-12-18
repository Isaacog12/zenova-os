# Feature and evidence status — test-2-copy

This source inventory was reviewed at branch head
`d1ab3a1838d3006318ee800b6fbf2af6f3a03f05` (18 December 2026).

## Meaning of the labels

- **IN SOURCE** — code, package manifest, script or configuration exists at
  the audited branch head. This does not prove that it executes successfully.
- **PROVEN BY CI** — the specific static validator or unit test named in the
  evidence column passed. The current audited head has not yet completed CI;
  historical results are identified by their exact commit below.

## Inventory

| Area / feature | Status | Evidence and limitations |
|---|---|---|
| Debian 13 Trixie amd64 Live-build configuration | **IN SOURCE** | Repository config invokes `config/auto/config` with Trixie and non-free-firmware. The former bad `config/common` check was replaced with effective `lb config --dump` inspection; this revised check has not yet run on a successful build. |
| GNOME Shell, Mutter, GDM and Wayland foundation | **PROVEN BY CI** | Static desktop checks passed on historical commit `dabc781534cef4ef1944a98092241cb3bdc12253`. No booted ISO or visual result. |
| Dash2Dock Lite, Blur My Shell and AppIndicator configuration | **IN SOURCE** | Download pin and config exist. The hook now validates Dash2Dock's GNOME Shell 48 metadata before installation; the new guard has not yet been executed in CI. |
| WhiteSur icons and WhiteSur cursors | **PROVEN BY CI** | Static WhiteSur checksum/config/parity checks passed on `dabc781...`. The actual ISO icon audit has not run. SourceForge archive bytes were not downloaded during this audit. |
| Original Zenova artwork and wallpapers | **IN SOURCE** | SVG assets and installer script are present; not visually inspected from a booted ISO. |
| Zenova Control Centre and quick actions | **IN SOURCE** | AUD-MAJ-01 wires its desktop entry to the GTK4 application and replaces missing commands with applications in the package manifests. The added regression test has not run on the current head. |
| Zenova Launchpad and searchable application launcher | **IN SOURCE** | Python source and desktop entry are present; not runtime tested. |
| Time-aware wallpaper service | **IN SOURCE** | Service and autostart configuration are present; not runtime tested. |
| GTK4 APT Update Manager | **PROVEN BY CI** | Source/unit checks passed on historical `dabc781...`; no installed-VM package transaction tested. |
| Guided free-space disk picker | **PROVEN BY CI** | 74 static installer checks and 36 unit tests passed on `dabc781...`. AUD-MAJ-02 added a logical-sector-size race guard and regression test after that run; the new test is not yet executed. |
| Root-only ext4 formatting guard and existing-partition preservation checks | **PROVEN BY CI** | Existing mocked unit coverage passed on `dabc781...`; no actual QEMU disk-write proof. |
| Calamares custom partition job and EFI handoff | **PROVEN BY CI** | Static configuration checks passed on `dabc781...`; full Calamares execution and installed boot remain unproven. |
| Advanced manual partitioning | **PROVEN BY CI** | Static checks confirm a separate Advanced Calamares configuration; not runtime tested. |
| AppArmor and firewalld baseline | **PROVEN BY CI** | 17 static security checks passed on `dabc781...`; kernel/service enforcement after boot is untested. |
| Debian security-only unattended updates | **PROVEN BY CI** | Static security configuration checks passed on `dabc781...`; no installed-system update cycle tested. |
| APT and Flatpak application paths | **IN SOURCE** | Package profiles and GNOME Software plugin entries exist; package installation has not been tested in an ISO. |
| AppImage support foundation | **IN SOURCE** | FUSE and compatibility packages are listed; no AppImage execution test. |
| Optional Wine/Winetricks support | **IN SOURCE** | Installer script exists; compatibility is app-specific and untested. |
| Optional Waydroid support | **IN SOURCE** | Installer script exists; binder, graphics and APK compatibility untested. |
| Signed UEFI packages and Zenova GRUB wrapper | **PROVEN BY CI** | Static source checks passed on `dabc781...`; real shim/GRUB copy, NVRAM entry and Secure Boot boot have not been proven with Debian's real binaries. |
| Production ISO build | **IN SOURCE** | Build workflow and scripts exist. The latest GitLab build never reached `lb build`. |
| QEMU boot and installed-disk acceptance | **IN SOURCE** | Test scripts and acceptance-only ISO overlay are present. No passing ISO boot/install workflow exists. |

## Executed CI evidence (historical)

**GitLab pipeline 3220316226**, commit
`dabc781534cef4ef1944a98092241cb3bdc12253`:

- `lint-and-validate`: passed.
- Security validator: 17 checks, zero failures.
- Installer validator: 74 checks passed.
- WhiteSur icon validator: passed.
- Python unit tests: 36 passed.
- `build-iso`: failed before `lb build`, because the old verifier searched
  only `config/common` for Trixie even though Live-build reported a
  `debian/trixie/amd64` config tree.

## CI state for the audited head

- Source fixes now extend through commit `529068399118e44bc8c1be779093fa7eb48ae307`; the current report/evidence commit is documentation-only on top of that source snapshot.
- GitLab project 90494143 is marked for deletion; its `test-2-copy` branch
  remains at `dabc781...` and the token cannot push to it.
- GitHub Actions run #385 was created for the current audited head. Its
  validation job has no steps, no assigned runner log and no downloadable log.
  The ISO job was skipped. This is runner/startup failure, not source validation.
- No current-head static validation result is available.
- No ISO artifact exists from a successful build.
- No QEMU boot, installer transaction or installed-system boot has passed.

The next gate is to sync this exact branch head to GitLab, get current-head
source validation to pass, and run the ISO build. Do not add features or test
against a physical disk before the ISO boots in QEMU.

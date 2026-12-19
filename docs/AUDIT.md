# Zenova pre-build audit

**Repository:** `Isaacog12/zenova-os`  
**Branch:** `test-2-copy`  
**Source snapshot audited:** `529068399118e44bc8c1be779093fa7eb48ae307` (the report is committed in a documentation-only commit on top of this source snapshot)  
**Audit date:** 18 December 2026  
**Scope:** source/configuration review and repairs only. No files on `main` or `test-2` were changed.

## Executive result

**Do not treat this branch as build-cleared yet. No successful ISO build or QEMU boot has been demonstrated.**

The former Live-build suite-verification bug has been corrected in source: the pipeline invokes `config/auto/config` and examines `lb config --dump`, rather than assuming the Trixie setting must be in `config/common`. That correction has not reached a successful build.

The current operational blocker is CI access:
- GitLab project ID `90494143` is marked for deletion on 18 December 2026, its path has been changed to `tifebot/zenova-os-deletion_scheduled-90494143`, and its `test-2-copy` branch is still at old commit `dabc781...`. The connected GitLab token cannot push to it.
- GitHub Actions runs #385 through #390 for recent audit heads failed before the validation job reported any steps. The job response has `steps: null`, `logs_url: null`; downloading the log returns 404. The ISO job is skipped. These are runner/startup failures, not code-validation results. The latest result should be checked against the exact current head before each retry.
- The only completed GitLab source validation is historical, on `dabc781534cef4ef1944a98092241cb3bdc12253`: 17 security checks, 74 installer checks and 36 Python tests passed. That run is not evidence for later audit commits.

## Audit boundary

The GitHub API tree was enumerated (186 entries before removal of the stale Greetd tmpfiles file). The review traced the active build workflows, configuration entry point, both package lists, the one local chroot hook, the desktop launchers/services, Calamares modules/configuration, guided storage writer, GRUB wrapper, CI scripts/tests, QEMU overlay, and the requested documentation set.

The environment did not contain a checked-out repository. Therefore I could not run the requested source commands against a local checkout, nor could I resolve all package candidates from a local Debian Trixie package index. The code review below is based on the actual GitHub branch files retrieved through the connected repository API. It is not represented as an executed local test.

---

## Findings

Severity definitions: **BLOCKER** means the first build/CI run cannot be relied on or cannot proceed; **MAJOR** means boot/install safety or runtime operation is not established; **MINOR** means a documentation, maintainability or validation gap that does not by itself prevent the first build.

| ID | Severity | File and line | Problem | Fix | Status |
|---|---|---|---|---|---|
| AUD-BLK-01 | BLOCKER | GitLab project `90494143`; branch `test-2-copy` | Project is marked for deletion, path-renamed, branch is still at `dabc781...`, and push is denied. GitLab is not currently a usable mirror of the audited GitHub head. | Restore the project from GitLab's pending-deletion area, or create a replacement project and configure its remote/mirror. Then push the exact GitHub `test-2-copy` ref and compare SHAs before starting CI. | **needs me** |
| AUD-BLK-02 | BLOCKER | `.github/workflows/build-live-image.yml:33-40,102-107`; runs #385-#387 | GitHub validation jobs failed before steps were assigned; no step list or downloadable trace exists. The current branch therefore has no current-head CI result. | Check repository Actions availability, hosted-runner allocation/usage and account/repository restrictions. Re-run the fast source gate and require a real step log before interpreting any source failure. | **needs me** |
| AUD-BLK-03 | BLOCKER | `config/package-lists/zenova-base.list.chroot`; `config/package-lists/zenova-desktop.list.chroot`; `config/auto/config:6-18` | There are 126 manifest entries (39 base + 87 desktop), with five repeated names and 121 unique package names. A new CI verifier now requires all 126 entries, resolves every unique package with `apt-cache policy` inside Debian Trixie/amd64, and downloads/checks the pinned WhiteSur and Dash2Dock archives. This gate has not been executed yet; package availability and archive hashes remain unproven until its CI log is produced. | Run `scripts/verify-build-dependencies.sh` in the new Debian Trixie/amd64 CI container and preserve its complete missing-package/archive-mismatch list. Do not claim resolution until the job passes. | **unverifiable offline** |
| AUD-BLK-04 | BLOCKER | `.gitlab-ci.yml:52-109`; `scripts/diagnose-live-build-runner.sh` | The GitLab job uses a shared Kubernetes runner. Project YAML cannot establish whether that runner permits chroot mounts, proc/devpts/sysfs mounts, loop devices and the required mount namespace/capabilities. The diagnostic script exists but is not run before `lb build`. | Once GitLab is restored, execute the runner diagnostic in that same job/runner and retain its output. If capabilities are restricted, use a runner whose administrator enables the required build operations or use the GitHub-hosted ISO job. | **needs me** |
| AUD-BLK-05 | BLOCKER | `scripts/install-whitesur-icons.sh`; `config/hooks/normal/010-enable-gdm.hook.chroot:7-18` | WhiteSur's SourceForge archive bytes and SHA-256 were not downloaded and independently checked during this audit. The Dash2Dock v50.1 release ZIP bytes were also not downloaded here. A wrong/unavailable URL or mismatched digest stops the chroot hook and therefore the ISO build. | Before relying on the pins, download each exact asset from its configured URL, calculate SHA-256 locally, inspect the archive layout and license file, and compare the Dash2Dock metadata UUID and shell-version field. The build scripts fail closed on digest/metadata mismatch. | **unverifiable offline** |
| AUD-MAJ-01 | MAJOR | `config/includes.chroot/usr/share/applications/zenova-control-center.desktop`; `config/includes.chroot/usr/lib/zenova/control_center.py:189-198,278` | The Control Centre launcher previously opened stock GNOME Control Center instead of Zenova's GTK4 application, and quick actions referenced absent commands (Thunar, Mousepad, Atril, Foot, wdisplays and nm-connection-editor). | Launcher now runs the custom Control Centre. Quick actions now use shipped applications (Nautilus, GNOME Text Editor, Evince, GNOME Terminal, GNOME Control Center pages, Pavucontrol and Blueman). A regression test was added. | **fixed** |
| AUD-MAJ-02 | MAJOR | `installer/zenova_storage.py:229-230`; installed copy under `config/includes.chroot/usr/local/share/zenova/` | The helper re-read the disk after confirmation but did not reject a logical-sector-size change between the original snapshot and the fresh snapshot. That could invalidate sector-to-byte calculations. | It now aborts before the partition-table write if the fresh logical-sector size differs; a regression test asserts no write command is issued. | **fixed** |
| AUD-MAJ-03 | MAJOR | `installer/zenova_storage.py`; installed copy under `config/includes.chroot/usr/local/share/zenova/` | The original sequence relied on path-based revalidation immediately before `parted`, leaving a hot-unplug/path-replacement and concurrent Zenova-writer race. | The helper now opens the selected block device, acquires an exclusive advisory `flock`, keeps that descriptor open through partition creation and formatting, checks the device node still resolves to the locked block-device inode before each write, and revalidates disk identity, GPT layout, sector size and existing partitions before `parted` and `mkfs`. Regression tests assert lock-before-revalidation, lock-held-through-both-writes and lock-contention safe-stop. **Residual limitation:** `flock` is advisory; unrelated tools that ignore the lock can still race. The held descriptor and path checks reduce device replacement risk but do not constitute a kernel-enforced exclusive block-device claim. QEMU hotplug/concurrent-writer tests remain required. | **mitigated in source; external-writer qualification pending** |
| AUD-MAJ-04 | MAJOR | `config/includes.chroot/usr/local/sbin/zenova-grub-install:32-111`; `tests/test_test2_install_update.py` | The wrapper checks EFI free space, invokes the signed GRUB installation path, requires `EFI/Zenova/grub.cfg`, and verifies a Zenova NVRAM entry. The current unit test uses fake `grub-install` and `efibootmgr` binaries; it cannot prove Debian's actual signed GRUB/shim package writes the required paths or that firmware boots them. | Run the exact built ISO through the UEFI/OVMF acceptance workflow with Secure Boot both enabled and disabled. Inspect `EFI/Zenova`, the NVRAM entry and the installed-disk boot log. | **needs me** |
| AUD-MAJ-05 | MAJOR | `config/hooks/normal/010-enable-gdm.hook.chroot:29-62`; `config/includes.chroot/etc/xdg/autostart/`; `config/includes.chroot/etc/calamares/settings.conf:3-27` | GDM autologin, GNOME session startup, dock extension load, wallpaper service, live installer autostart, and the Calamares sequence are source-configured, but no successful ISO has been booted to prove the desktop or installer launches. | Build one ISO, boot it in QEMU/OVMF, capture the desktop, check the live user and autostart, open the disk picker, then cancel without writes before starting the full install matrix. | **needs me** |
| AUD-MAJ-06 | MAJOR | `config/includes.chroot/etc/calamares/settings.conf`; `config/includes.chroot/etc/calamares-advanced/settings.conf`; `tests/qemu-acceptance/settings.conf` | The sequence invoked `shellprocess@cleanup`, `shellprocess@acceptance-user` and `shellprocess@acceptance-cleanup`, but had no `instances` entries mapping these aliases to `shellprocess-cleanup.conf` and the QEMU config files. The validator only checked sequence strings, so this defect could pass source validation while cleanup/acceptance jobs failed to load their intended scripts. | Added explicit `instances` mappings in normal, Advanced and QEMU settings; added the Advanced cleanup config copy; added validator and unit-test coverage for all five instance mappings. | **fixed** |
| AUD-MAJ-11 | MAJOR | `config/includes.chroot/etc/tmpfiles.d/zenova-tuigreet.conf` (removed) | The GNOME/GDM image still carried a tmpfiles rule for `_greetd`, although no `greetd` package is in either package manifest. This stale early-boot rule was unrelated to the active display manager and could make tmpfiles setup emit an error. | Removed the obsolete rule and added a desktop validator plus regression test that reject its return. | **fixed** |
| AUD-MIN-02 | MINOR | `config/hooks/normal/010-enable-gdm.hook.chroot:5-24`; `scripts/validate-desktop.sh:59-67` | The dock extension was pinned, but the hook did not enforce GNOME Shell 48 compatibility from downloaded metadata. | Added a check that the metadata declares shell version 48 and a regression assertion. Upstream v50.1 metadata was inspected and lists 48; the actual release ZIP is still subject to the build-time digest check. | **fixed** |
| AUD-MIN-03 | MINOR | `README.md`; `docs/ARCHITECTURE.md`; `docs/DESKTOP.md`; `docs/ROADMAP.md`; `docs/INSTALLER_SPEC.md`; `installer/README.md`; `docs/HARDWARE.md` | Several documents described Papirus, a manual-partitioning normal flow, a read-only storage planner, or the retired labwc/Waybar desktop. | Updated them to WhiteSur, the guided free-space picker as the normal flow, Advanced Calamares as the manual path, a real partition-writing helper, and GNOME/Mutter. | **fixed** |
| AUD-MIN-04 | MINOR | `docs/MIGRATING.md`; `docs/FIRST-RUN.md`; `docs/THIRD-PARTY.md` | Docs incorrectly implied the branch was only defined once and retained the old `Tifebot/zenova-os` mirror details. WhiteSur archive provenance and Dash2Dock licence availability were overstated. | Corrected the branch-filter synchronization instructions, removed stale owner-specific mirror instructions, and explicitly marked the undownloaded archive/ZIP licence contents as unverified. | **fixed** |
| AUD-MIN-05 | MINOR | `scripts/prepare-qemu-acceptance-iso.sh:17-28`; `tests/qemu-acceptance/shellprocess-acceptance-user.conf`; `tests/qemu-acceptance/shellprocess-acceptance-cleanup.conf` | QEMU testing deliberately injects a temporary test user, serial-getty access and a narrowly scoped passwordless `efibootmgr` rule into a separate acceptance ISO. These test settings must remain isolated from the production image. | Source checks reject test markers in production chroot inputs; the overlay script first checks the built production ISO, then adds the test-only files to a separate ISO. The temporary serial/efibootmgr access is retained in the disposable test VM until verification completes. | **fixed** |
| AUD-MIN-08 | MINOR | `installer/calamares-zenova-partition/main.py`; installed copy under `config/includes.chroot/usr/local/share/zenova/calamares-zenova-partition/main.py` | The custom Calamares job wrote the boot disk global-storage object under `bootloader`, while the current Calamares bootloader module reads `bootLoader`. The normal guided route is UEFI, but the old key would not be consumed by the current BIOS bootloader path. | Corrected both source and installed copy to `bootLoader`; added a regression assertion. | **fixed** |
| AUD-MIN-12 | MINOR | `scripts/validate-desktop.sh:57`; `tests/test_test2_install_update.py` | The actual dconf profile correctly contains both `user-db:user` and `system-db:local`, but the desktop validator checked only the system database and would not catch accidental loss of the writable user database. | Added the user database assertion to the validator and a regression test. No dconf profile content change was required. | **fixed** |
| AUD-MIN-13 | MINOR | `README.md`; `docs/FEATURE-STATUS.md`; `docs/BUILDING.md` | Evidence text could be read as if historical CI results applied to later untested audit commits. | Updated the branch/evidence snapshot, separated historical results from the current runner failure, and stated that no ISO/QEMU result exists. | **fixed** |
| AUD-MIN-14 | MINOR | `config/security-policy.md` | “Screen lock enabled with configurable timeout” read as a delivered default, but this branch does not set an explicit GNOME idle timeout in its dconf configuration. | Marked the file as target policy rather than implementation attestation and stated that effective GNOME lock behaviour needs a booted-image check. | **fixed** |

---

## Build-chain trace

1. `.zenova-ci.env` declares `test-2-copy`, Debian `trixie`, `amd64`.
2. GitHub Actions runs fast source validation on pushes; its ISO job is manual (`workflow_dispatch`). GitLab has a validation stage followed by the ISO build stage on the development branch.
3. Both ISO jobs clean generated Live-build state, invoke `config/auto/config`, capture `lb config --dump`, check Trixie and `non-free-firmware`, then call `lb build`.
4. `config/auto/config` uses `binary-images iso-hybrid`, `syslinux,grub-efi`, Secure Boot enabled, Debian installer set to `none`, and archive areas `main contrib non-free non-free-firmware`.
5. Live-build installs both chroot package lists, includes `config/includes.chroot`, then executes `config/hooks/normal/010-enable-gdm.hook.chroot`. The hook downloads/pins the Dash2Dock ZIP, checks its UUID and GNOME 48 metadata, compiles its schemas, installs WhiteSur, enables GDM/AppArmor/firewalld, updates dconf, installs the guided picker/helper/Calamares module and configures GDM autologin.
6. The build then finds the ISO, runs the ISO icon audit, copies the artifact, and records SHA-256.
7. The separate manual QEMU workflow verifies the exact build run/branch/SHA, downloads the ISO, audits it, creates a separate acceptance-only overlay, and boots/tests the result.

**Live-build hook mode:** the local hook is mode 0644 in Git, but Live-build's chroot hook runner copies local hooks into the chroot and runs `chmod +x` on the copied file if needed before execution. Therefore the repository mode alone is not a confirmed hook-execution defect. See the upstream [Live-build chroot hook runner](https://github.com/debian-live/live-build/blob/debian/scripts/build/chroot_hooks).

**No `config/archives` directory or Zenova-specific APT archive exists in this branch.** The configured package sources are Debian Trixie and the optional Trixie backports source added only by the user-run Waydroid compatibility helper.

## Package-manifest review

- Base list: 39 entries.
- Desktop list: 87 entries.
- Total entries: 126; five names are repeated across the two lists (`sudo`, `curl`, `pkexec`, `pipewire`, `wireplumber`). Repetition across profiles is harmless for APT; neither individual list had an internal duplicate.
- Archive components in the build config include main, contrib, non-free and non-free-firmware.
- Selected packages were checked against Debian Trixie package pages, including the firmware packages, signed GRUB/shim, GNOME Shell/GDM, GNOME Software plugins, PipeWire Pulse and power-profiles-daemon. This is **not** a full package-candidate simulation.

Full package resolution remains open. The local container had zero APT index files, so `apt-cache policy` could not tell whether every one of the 126 package names has an amd64 candidate in the selected components. The earlier missing-candidate errors for firmware/evince/libfuse2t64 happened in the old wrong-suite build. Correcting the suite/components is necessary but does not prove that every package now resolves.

## Downloads and licenses

| Asset | Configured source/pin | Review result |
|---|---|---|
| Dash2Dock Lite | GitHub release v50.1 ZIP; SHA-256 `40df45f7da7672031227b0ea70ab94495c603ab92e373c09a3a1328ad31cfa64`; UUID `dash2dock-lite@icedman.github.com` | Upstream tag and metadata inspected; metadata declares GNOME Shell 48. The hook checks digest, UUID and shell-version. The release ZIP bytes and its embedded licence notice were not downloaded independently in this audit. |
| WhiteSur icons | SourceForge 2026-09-10 archive; SHA-256 `4138dbfcaed118b2d5550e22a24a2b36eca51ab3573bcf178449ebf9f4ce1f85` | URL and pin read from the actual script. Archive bytes, URL availability and correspondence to the recorded Git commit were not verified by downloading the archive. The script fails closed on a digest mismatch. |
| WhiteSur cursors | Immutable commit `e190baf618ed95ee217d2fd45589bd309b37672b` | Upstream commit/tree and licence path inspected. Installer checks out the exact commit and copies its licence notice. |
| Debian packaged GNOME extensions | Debian Trixie packages for Blur My Shell and AppIndicator | Package metadata indicates GNOME 48 compatibility for the inspected Trixie versions; final load is QEMU/runtime-only. |

The repository root licence is MIT for Zenova's own code. WhiteSur's GPL-3 notices are copied into the image by the icon installer. The cursor installer copies the cursor licence. Dash2Dock is downloaded as a release ZIP and is not vendored; check the actual ZIP's licence file and preserve the appropriate notice before redistribution.

## Desktop review

- Target session is GNOME Shell + Mutter + GDM; the active package manifest contains GNOME packages and omits labwc/Waybar/Wofi/greetd.
- GDM configuration is written by the chroot hook; live-config creates the `zenova` session user from the boot parameters.
- Dconf selects Inter, WhiteSur-dark, WhiteSur-cursors, dock settings and the enabled extension UUIDs. The dconf profile itself correctly contains `user-db:user` followed by `system-db:local`.
- Dash2Dock's configured key names were compared with the upstream v50.1 gschema. The hook runs `glib-compile-schemas` for the extension schemas; this command was not executed in the local audit environment.
- The installer, Control Centre, Launchpad, Update Manager and wallpaper launchers point to source paths copied by the hook or chroot includes. The Control Centre desktop entry/quick actions were repaired in AUD-MAJ-01.
- The removed Greetd tmpfiles rule was stale and referred to an account not created by the GDM image.
- `90-zenova-rendering.conf` still sets `WLR_RENDERER_ALLOW_SOFTWARE=1`, a legacy wlroots setting that does not configure Mutter. It is likely inert under the GNOME session and should not be treated as software-rendering support.

Desktop configuration is source-reviewed, not visually or interactively accepted. GDM autologin, shell extensions, dock, icons, Control Centre, Launchpad, wallpaper transitions and app launching must be checked from the first booted ISO.

## Installer and disk-safety review

Normal path:
- Live GNOME autostart launches the Zenova disk picker.
- The picker displays existing partitions and selectable unallocated free-space extents.
- The automatic path requires GPT, one readable FAT EFI System Partition, no mounted partitions and at least 20 GiB free.
- User confirmation names the selected disk/free extent and warns that the existing EFI partition is reused without formatting.
- The privileged helper rediscovers and compares disk identity, partition table, existing partition records, free extent, EFI UUID/PARTUUID and ESP free capacity.
- ESP is mounted read-only for a capacity check. It must have at least 32 MiB free before partition creation.
- After the confirmation snapshot, the helper now also rejects a changed logical-sector size.
- It invokes `parted ... unit s mkpart` for the selected sector range, runs `partprobe` and `udevadm settle`, checks existing partitions and verifies that the new partition matches the expected start/size.
- Only the newly discovered root partition is formatted with `mkfs.ext4`. The existing ESP and existing partition records are rechecked; a root-owned plan is written for the custom Calamares job.
- The custom job passes the root and existing EFI partition to Calamares. Normal Calamares settings execute the custom job, mount, unpackfs, machine ID, fstab, locale/user setup, initramfs, bootloader, cleanup and unmount. Advanced partitioning is a separate Calamares configuration.

**Important residual safety boundary:** the final disk check and subsequent path-based `parted`/format commands are not atomic with respect to hot-unplug or a concurrent external partition-table writer. The helper has strong revalidation and post-write checks, but that is not a formal guarantee against a device-path race. No real virtual-disk transaction has run yet. Do not install to a physical disk.

**GRUB boundary:** the wrapper refuses inadequate ESP free space, requires `EFI/Zenova/grub.cfg` beside the signed image, and verifies a firmware entry labelled Zenova. The unit test uses fake external tools. Only QEMU/OVMF with the real Debian signed GRUB/shim packages can prove the exact EFI output and boot path.

Calamares uses a 90 MiB recommended / 32 MiB minimum ESP size in its partition configuration. The QEMU fixture uses a 100 MiB ESP. This size pairing has not been runtime-tested with the complete installed EFI payload.

## Validators and tests: what they do and do not prove

| Validator/test | Actual scope | What it does not prove |
|---|---|---|
| `scripts/validate-ci.sh` | bash/sh syntax, Python compile/compileall, selected YAML parsing, file parity, static validators, QEMU-fixture presence/isolation checks and unittest discovery | Does not run ShellCheck, Pyflakes, Yamllint, Actionlint, xmllint, desktop-file-validate, a full GLib schema compile of all shipped settings, or an APT package simulation. |
| `scripts/validate-desktop.sh` | package/setting string checks, selected YAML parsing, wallpaper SVG XML parsing, shell syntax, selected legacy-reference checks | Does not start GDM/GNOME, validate all desktop entries, prove all GSettings schemas/keys exist, or exercise extension load. |
| `scripts/validate-security.sh` | static configuration assertions for AppArmor, firewall, unattended upgrades, kernel args and related defaults | Does not prove service enforcement or kernel LSM state after boot. |
| `scripts/validate-installer.sh` | Calamares YAML plus static/string safety assertions (74 checks historically) | Does not perform real partition writes, prove parted's on-disk result, test device removal races, or install/boot GRUB. |
| `scripts/validate-icons.sh` | pinned source/config/launcher checks and source parity | Does not audit the actual installed ISO; that happens only after ISO creation. |
| `tests/test_zenova_guided_installer.py` and `tests/test_test2_install_update.py` | unit tests with mocked command results and fake external tools | Do not replace the QEMU installer run; in particular, the fake GRUB test cannot validate real signed GRUB output. |

The existing GitLab job installs `desktop-file-utils` but `validate-ci.sh` does not currently call `desktop-file-validate`. CI service parsers accepted the prior workflow/ pipeline definitions, but the full YAML linters were not available in this local environment.

## Test-only hooks and CI runner requirements

- QEMU-specific Calamares settings, automation Python, desktop entry and Polkit rule live under `tests/qemu-acceptance/`.
- `scripts/validate-ci.sh` rejects a `zenova-qemu-acceptance` marker in production chroot inputs.
- `scripts/prepare-qemu-acceptance-iso.sh` extracts the production ISO and refuses to overlay the test files if the production image already contains those markers. It then creates a separate acceptance ISO.
- The acceptance overlay adds its temporary test user, serial-getty and narrowly scoped passwordless `efibootmgr` access to the disposable VM only. The cleanup step retains serial/NVRAM verification access until the installed VM has been checked. These files are not intended for the production ISO.
- GitLab's shared Kubernetes runner must permit the mount/chroot/loop-device operations needed by Live-build; project YAML cannot grant those runner-admin capabilities.
- GitHub's build job uses a 120-minute timeout and a hosted Ubuntu runner. QEMU acceptance is a separate 240-minute job using software emulation; KVM is not required by the workflow.
- The QEMU disk fixture uses a 100 MiB ESP, 200 GB NTFS partition and remaining free space. It checks NTFS/EFI byte preservation; its EFI placeholder files do not constitute a bootable Windows installation.

## Hardcoded names, URLs and secrets

- `.zenova-ci.env` is the source of truth for branch, suite and architecture. GitLab branch rules and the GitHub pull-request base filter also spell out `test-2-copy`; docs now state that these must be synchronized when the development branch changes.
- `config/includes.chroot/usr/lib/os-release` points HOME_URL/SUPPORT_URL/BUG_REPORT_URL at `https://github.com/Isaacog12/zenova-os`. This is a project identity value, not a credential; change it if the repository owner/path changes.
- External download URLs are expected pins for Dash2Dock and WhiteSur; the optional Android installer adds Debian's Trixie backports URL only when explicitly run.
- No signing private key is intended to be stored in the tree. A targeted search on the old GitLab branch found no matches for private-key headers or common GitHub token prefixes, but that is not a comprehensive current-head secret scan.

## Static tools: executed commands and results in this environment

The tool container had no repository checkout at `/`, `/mnt/data/zenova-os`, `/workspace/zenova-os` or `/home/oai/zenova-os`. The following capabilities were checked:

| Tool / command | Result |
|---|---|
| `shellcheck` | Not installed (`command -v` returned no path). |
| `bash` | Available at `/usr/bin/bash`; source files were not mounted, so project `bash -n` could not be run. |
| `python3` | Available, version 3.13.5; project files were not mounted, so `py_compile`/Pyflakes against the repo could not be run. |
| `pyflakes`, `yamllint`, `actionlint`, `xmllint`, `desktop-file-validate`, `glib-compile-schemas` | Not installed. |
| `git`, `apt-cache` | Available. |
| `lb`, `qemu-system-x86_64` | Not installed. |
| `/var/lib/apt/lists` | Zero package index files. |

Exact command results:
```text
PWD=/
Repository checkout candidates:
MISSING /
MISSING /mnt/data/zenova-os
MISSING /workspace/zenova-os
MISSING /home/oai/zenova-os

shellcheck, pyflakes, yamllint, actionlint, xmllint,
desktop-file-validate, glib-compile-schemas, lb,
qemu-system-x86_64: NOT INSTALLED

APT package index count: 0
```

```text
$ apt-cache policy live-build firmware-linux firmware-linux-nonfree firmware-misc-nonfree gnome-shell calamares
gnome-shell:
  Installed: (none)
  Candidate: (none)
  Version table:
```
This is caused by the empty local APT index; it is **not** evidence that GNOME Shell or the other packages are absent from Debian.

```text
$ python3 -m unittest discover -s tests -v
ImportError: Start directory is not importable: 'tests'
```
This occurred because the checkout was not present in the container. It is not a failure of Zenova's test suite.

The following requested source commands were not executable here for the same missing-checkout reason:
- `bash -n config/auto/config` and all shell scripts;
- `python3 -m py_compile` and Pyflakes on project Python;
- Yamllint/Actionlint on CI YAML;
- xmllint on XML, desktop-file-validate on desktop entries;
- glib-compile-schemas on schema directories;
- the repository's unittest suite.

## Evidence categories

### Proven by executed tools or CI

1. GitHub API reads confirmed the audited branch/ref and source tree; the audit fixes were committed to `test-2-copy`.
2. GitLab API confirmed project 90494143 is marked for deletion and its old development branch is behind the GitHub branch.
3. GitLab pipeline 3220316226 on `dabc781...` actually passed historical source validation: 17 security checks, 74 installer checks, WhiteSur static validation and 36 Python unit tests. The build job failed before `lb build`.
4. GitHub Actions runs #385, #386 and #387 (and the subsequent docs-only run) returned failed validation jobs with no steps/log URL; those runs did not execute the source checks.
5. Public Debian package metadata was checked for a subset of relevant Trixie packages. The complete 126-package candidate check remains open.
6. Upstream Dash2Dock v50.1 metadata was inspected and includes GNOME Shell 48. The SourceForge WhiteSur archive and Dash2Dock release ZIP bytes were not downloaded in this audit.
7. Local tool availability and the empty APT index were executed and reported above.

### Read from source and believed internally consistent, but not executed here

- Build options, package manifest composition, hook command dependencies and installation paths.
- GDM/autologin, dconf, desktop entries, wallpaper service and Python application wiring.
- Calamares settings/module names, module paths, Polkit rule, cleanup and guided installer control flow.
- Sector arithmetic, partition-record comparisons, ESP read-only capacity check, post-partition verification and root-only ext4 formatting.
- Test overlay separation and the source-level production marker checks.

### Can only be proven by a successful ISO build, QEMU or real hardware

- Every package resolves from the configured Debian Trixie components/amd64 architecture.
- SourceForge/ZIP URLs are reachable and exact download hashes match the pinned bytes.
- The actual live ISO boots through BIOS/UEFI and reaches GDM/GNOME.
- GDM autologin, Dash2Dock, Blur My Shell, AppIndicator, WhiteSur, wallpaper service, Control Centre, Launchpad and the installer work in the live session.
- Calamares completes an install, signed GRUB files land beside the expected configuration, NVRAM is correct, Secure Boot works, and the installed disk boots.
- The selected free-space transaction preserves the ESP and NTFS contents byte-for-byte and survives sector alignment/4K-sector cases.
- No hot-unplug or concurrent device change can race the final disk checks.
- Hardware rendering, 4 GiB performance, suspend/resume, Wi-Fi, Bluetooth, audio and display support.

## Documentation claims corrected

- Papirus references were replaced with WhiteSur where WhiteSur is the configured icon theme.
- The normal installer is documented as the guided free-space picker; manual partitioning is the separate Advanced Calamares path.
- The storage helper is no longer described as read-only: it is a privileged partition writer, while the older informational storage planner remains non-writing.
- The previous labwc/Waybar/wlroots desktop descriptions were replaced with GNOME Shell + Mutter.
- Build/evidence docs now distinguish historical CI from the untested current head.
- Migration and first-run docs no longer assume the former Tifebot mirror path; branch filters are documented as synchronization points.
- Third-party docs distinguish the actual WhiteSur SourceForge archive from the recorded upstream Git commit and mark the undownloaded asset/license contents as unverified.
- Security policy now labels the screen-lock timeout as a target requirement, not a delivered implementation claim.

## Required next gate

1. Restore/recreate GitLab project 90494143, or stop using that pending-deletion project and configure a healthy mirror.
2. Push the exact GitHub `test-2-copy` head and compare GitHub/GitLab SHAs.
3. Obtain a real source-validation log from a runner, then run the ISO build.
4. Inspect the effective Live-build dump, package-resolution log and runner mount/loop diagnostics.
5. Boot that first ISO in QEMU/OVMF before any physical-disk installation.

No feature expansion is in scope before the first ISO builds and boots.

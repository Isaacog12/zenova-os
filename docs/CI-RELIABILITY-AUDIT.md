# Zenova CI and Build Reliability Audit

Audit date: 2026-12-16

## Operating decision

- GitHub `Isaacog12/zenova-os` is the canonical source repository.
- The pre-release audit branch has been merged into `main`; `main` is now the consolidated source of truth.
- GitLab is the external validation and ISO build environment because GitHub Actions execution is blocked by the account billing lock.
- GitLab must test the exact current GitHub `main` commit. A pipeline on an older imported copy is not current evidence.
- No new ISO should be downloaded or flashed until a current-source build passes SHA256 verification and the full SquashFS integrity test.

## Repository state verified on 2026-12-16

- GitHub `main` after consolidation: `8fcf0fdd85de71c9f938950f2ddac7c77e4a9537` (merge commit for PR #2).
- GitLab project `Isaacog12/zenova-os`, project ID `90355657`, `main` commit: `22091e7927e70eb952abd57dc7cd10cbcf1c6ab8`.
- GitHub `main` is 290 commits ahead of GitLab `main`; GitLab is not synchronized.
- The last known successful GitLab pipeline (`3203493277`) ran against `22091e79`, not the current GitHub source.
- `feature/zenova-desktop-experience` is an ancestor of the consolidated `main` and is 339 commits behind it; it contains no unique commits missing from `main`.
- `feature/zenova-pre-release-audit` was merged through PR #2 (34 commits, 12 changed files); its head was `8a188232e23542cab325828e124ec25009cdff2d`.
- Merge commit: `8fcf0fdd85de71c9f938950f2ddac7c77e4a9537`.

## Confirmed source defect corrected

`tests/test_update_delivery.py` expected the retired GitHub Pages deployment actions `actions/upload-pages-artifact@v3` and `actions/deploy-pages@v4`. The current release workflow publishes the signed archive to the separate `Isaacog12/zenova-apt` repository using `peaceiris/actions-gh-pages@v4`.

The test now checks the current external-repository target, `gh-pages` branch, publish directory and deployment token, and rejects the obsolete actions. The correction is merged into `main`; its test result remains pending GitLab validation.

## Installer bootloader safety finding

- The Debian-specific `efiBootloaderId: debian` is correct and must be preserved. Calamares documents that Debian's GRUB EFI binary expects `/EFI/debian`; changing the vendor ID to `zenova` can leave the machine at a GRUB prompt. See the upstream [Calamares known-issues note](https://calamares.codeberg.page/docs/deploy-issues/).
- `installEFIFallback: true` is not a safe blanket fix for firmware compatibility: the Calamares implementation copies its EFI binary directly to `/EFI/BOOT/BOOTX64.EFI` without checking whether another operating system already owns that path. That can overwrite an existing fallback loader and violate the dual-boot/data-preservation requirement.
- The setting therefore remains `false`, with an explanatory comment and regression test. A safe fallback implementation is still missing: it must preserve an existing fallback loader and create a Debian-compatible fallback/config only when the path is unused. Until then, the standard NVRAM boot entry is the configured path and firmware-specific fallback support remains unqualified.
- The configuration and test have not yet run in GitLab CI or been exercised in UEFI/BIOS virtual machines.

## Confirmed SquashFS integrity correction

- The ISO validator already extracted the embedded `filesystem.squashfs` and ran `unsquashfs -t`.
- Debian Trixie's `unsquashfs` distinguishes fatal corruption/I/O errors (exit 1) from non-fatal errors (exit 2). The `-strict-errors` option makes all errors fatal. The validator now runs `unsquashfs -t -strict-errors -no-progress` so the integrity gate fails closed.
- Added unit tests that assert full SquashFS test mode, strict error handling, full ISO media check, extraction and required live installer components.
- The code and tests are merged into `main` but have not yet been executed. This improves the gate; it does not prove a new ISO is clean until the GitLab build runs.

## Existing build and integrity protections in source

- Debian package builder validates Debian version syntax and creates the `zenova-desktop` package.
- Live-build entry point checks available disk space and required tools, resets generated live-build state, builds the package, checks runner mount/device-node support and package health.
- CI build checks `dpkg --audit` and `apt-get check` after chroot configuration.
- `scripts/validate-live-iso.sh` checks the complete ISO data area, requires both BIOS and UEFI El Torito boot entries plus hybrid USB system-area metadata, extracts `live/filesystem.squashfs`, runs strict `unsquashfs -t` over the filesystem and checks required live installer, greeter, welcome and updater files.
- ISO SHA256 manifest generation and self-verification are configured in GitLab CI.
- These are source-level protections. No current-source pipeline or ISO pass is claimed.

## Confirmed implementation boundaries and missing qualification

- Calamares is configured, but the full disk-writing flow has not been qualified on disposable UEFI/BIOS virtual disks or physical hardware.
- The GTK4 setup wizard is a first-run setup preview, not the disk installer and does not itself create the installed account or apply the password/time zone.
- The read-only storage preview is not the installer.
- Signed APT update code exists, but public archive reachability, first production release, installed-system upgrade and recovery/rollback remain unverified.
- Wine/Winetricks and Waydroid installation helpers exist; Windows and Android application runtime compatibility is not qualified.
- AppImage support, complete Android APK GUI workflow, Finder/Explorer modes, full workspace overview, several Control Center quick toggles, installer recovery and encryption remain roadmap work.
- The requested Windows `.exe` and Linux launchers for an extracted-ISO guided setup are now explicitly recorded as missing product work; the current ISO/Calamares installer is a separate booted-Live environment workflow.
- Hardware diagnostics collect inventory; they do not prove graphics acceleration, Wi-Fi, Bluetooth, audio, touchpad, battery, suspend/resume or multi-display operation.
- Performance scripts and plans exist; measured 4/8/16 GiB results and real laptop battery measurements are pending.

## CI configuration risks requiring the next audit pass

1. GitHub Actions workflows remain in the repository, including an ISO job that expects a self-hosted runner labelled `zenova-iso`. They must not be represented as executed while the account billing lock prevents Actions.
2. GitLab `.gitlab-ci.yml` on `main` runs `validate → build → publish`. The ISO job no longer waits for an already-published `InRelease` file; it embeds the verified public key and APT source, builds the ISO, runs strict SquashFS validation and stores the image in the Generic Package Registry. A version-tag-only `publish-apt` job runs after the build, signs the stable archive and pushes only the `gh-pages` branch of `Isaacog12/zenova-apt` using `ZENOVA_APT_DEPLOY_TOKEN`.
3. The GitLab publish job uses protected CI/CD variables for the private signing key, passphrase and GitHub deployment token. These variables still need to be configured after the repository is imported. GitHub Pages must be enabled on the public `zenova-apt` repository. No tag/release should be created until the signing key has been rotated and these settings are ready.
4. GitHub `.github/workflows/release.yml` remains as a fallback if GitHub Actions becomes available again. It publishes to the same GitHub APT repository; it is not the active release service in the current setup. The GitLab pipeline does not create a GitHub Release asset yet; it stores the ISO in the GitLab Generic Package Registry.
5. The GitLab pipeline changes are merged into `main` but have not been run on the imported current source. The stage order, YAML syntax, GitHub push authentication, Pages activation and remote signature verification all remain pending actual GitLab execution.

## Historical error and blocker ledger

| Reported issue | Current assessment | Action/status |
|---|---|---|
| Live USB boot: `Squashfs error: unable to read page block 44a34bf9` on an older image; reflashing the same 32 GB USB in DD mode did not resolve it | Root cause was never isolated. It could be a corrupt image, write/read media fault or a build-time filesystem problem; the old error alone cannot distinguish them. | Do not reuse that image. The current build now has full ISO media checking and strict SquashFS testing. A fresh image still needs to pass these checks and a read-back verification after USB writing. |
| GitLab mirror direction control would not open and only appeared to offer Push | UI issue prevented configuring the required GitHub-to-GitLab pull mirror. | Mirroring abandoned. Use a GitLab import or synchronization of GitHub `main`; do not configure Push mirroring. |
| GitHub Actions reported billing locked | Account-level billing restriction blocks workflow execution regardless of workflow correctness. | GitHub remains source; GitLab is the test/build service. No GitHub Actions success is claimed. |
| GitHub workflow reported `startup_failure` with zero jobs / retired workflow ID | Historical GitHub Actions workflow-run problem; no usable current build evidence. | Not relied on for current qualification. |
| GitLab build previously encountered `/dev/null`/`nodev` problems in the live-build chroot | This can cause package post-install scripts to fail in the chroot. | Existing runner diagnostic checks host/chroot `/dev/null`, private mount namespace and workspace capacity before continuing. Must still be exercised on the imported current commit. |
| GitLab ISO artifact upload returned HTTP 413 | The ISO exceeded the configured job-artifact upload limit. | Current GitLab CI uploads the large ISO to the Generic Package Registry and keeps only the checksum/download metadata as ordinary job artifacts. Registry permissions and current-run behavior still need verification. |
| Old GitLab pipeline reported success | It built commit `22091e79`, which is 290 commits behind current GitHub `main`. | Not evidence for the current source. |

## Release decision

**YELLOW / PENDING TESTING — NOT RELEASE-READY.**

Source consolidation is merged into `main`. Do not publish a release tag, download or flash a new ISO, or install onto a disk with important data until:
- the source audit and missing implementation work are complete;
- GitLab imports the exact reviewed commit;
- validation, unit tests, Debian package build and ISO build pass;
- the ISO checksum and complete SquashFS integrity test pass;
- QEMU UEFI/BIOS boot and disposable-disk installer tests pass;
- installed-system boot, update, security and recovery tests pass;
- physical hardware qualification is recorded separately.

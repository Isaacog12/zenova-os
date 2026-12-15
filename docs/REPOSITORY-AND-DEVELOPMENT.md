# Repository and Development Status

This is the release-control checklist for repository workflow. Status distinguishes source/configuration work from verified build and runtime qualification.

## Repository foundation

- [x] Private source repository established: `Isaacog12/zenova-os`
- [x] Zenova development merged into `main` with owner approval so the connected GitLab pipeline can run.
- [x] GitHub is the sole source of truth for Zenova source code.
- [x] Add a GitHub Actions workflow for source validation and Debian package construction.
- [ ] Verify the new GitHub Actions workflow completes successfully on `main`.
- [ ] Add and qualify an adequately sized ISO build runner; standard hosted validation runners are not assumed to have enough disk space for live-build.
- [ ] Implement a GitHub-compatible signed APT repository and release publishing route.
- [x] Debian package foundation and desktop/security validation scripts are committed.
- [x] Update system documentation and release-control checklists are committed.
- [x] Add GitLab Pages signed APT publishing and ISO trust-anchor bootstrap in source.
- [ ] Provision protected signing variables, enable public Pages access, publish the first signed release and verify an installed-system upgrade.

## Development and release gates

- [ ] [AWAITING RESULT] Obtain a successful GitHub Actions validation/package workflow on `main`.
- [ ] [AWAITING RESULT] Obtain a successful ISO build and verify its SHA-256 checksum.
- [ ] [AWAITING RESULT] Boot the generated ISO in a disposable virtual machine.
- [ ] [AWAITING RESULT — requires manual laptop/USB access] Test Live USB on physical hardware across supported hardware profiles.
- [ ] [AWAITING RESULT] Test the installer against disposable virtual disks, including UEFI, BIOS where practical, and dual-boot scenarios.
- [ ] [AWAITING RESULT] Review the build artifact and qualification evidence before publishing a release.

## Current repository snapshot

- Repository: `Isaacog12/zenova-os` (private)
- Connected build branch: `main`
- Merge commit for the approved desktop implementation: `18e9660a69479605869e1a878dee98d0edc67d9a`
- GitHub Actions validation workflow: `.github/workflows/ci.yml`
- Legacy GitLab CI configuration: `.gitlab-ci.yml` (retained for future migration, not the current source-of-truth workflow).
- Latest CI reliability and runner preflight changes are committed directly to `main` so the connected GitLab pipeline can consume them.
- No successful GitHub Actions validation/package run has yet been verified. The current GitHub workflow does not build an ISO. No disposable-VM, installer or physical hardware qualification is being claimed.

## CI and runner qualification

- The GitHub workflow separates source validation and Debian package construction from the still-unimplemented ISO build/release job.
- The ISO build uses `saas-linux-medium-amd64` (50 GB storage); validation and Pages publishing use `saas-linux-small-amd64`.
- The build now requires 32 GiB free in `/work`, performs a private mount/unmount capability preflight before live-build bootstrap, checks device-node access on the build workspace, checks the generated chroot's writable `/dev/null`, and runs `dpkg --audit` plus `apt-get check` before ISO creation.
- The ISO is uploaded to GitLab's Generic Package Registry rather than placed inside the size-limited job-artifact archive. The SHA256 manifest is uploaded beside it. The build installs a versioned `zenova-desktop` Debian package and tests the final SquashFS before publishing.
- Runner capability checks are early diagnostics, not proof that a complete ISO build will succeed.
- GitLab account availability, runner execution, disk space, package resolution and registry permissions must be confirmed by the actual pipeline.

## Owner testing policy

- Mark physical laptop, Live USB, Wi-Fi/Bluetooth, battery, suspend/resume, graphics and dual-boot tests **AWAITING RESULT** until the owner can run them.
- Mark absent features, incomplete integrations, missing signing infrastructure and missing automation **MISSING**.
- Do not ask the owner to test a feature that is marked MISSING.
- Do not mark any item complete without a test result or verifiable build evidence.

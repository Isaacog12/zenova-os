# Repository and Development Status

This is the release-control checklist for repository workflow. Status distinguishes source/configuration work from verified build and runtime qualification.

## Repository foundation

- [x] Private source repository established: `Isaacog12/zenova-os`
- [x] Zenova development is maintained directly on GitHub `main`.
- [x] GitHub is the sole source of truth for Zenova source code.
- [x] Add a GitHub Actions workflow for source validation and Debian package construction.
- [ ] Verify the new GitHub Actions workflow completes successfully on `main`.
- [ ] Add and qualify an adequately sized ISO build runner; standard hosted validation runners are not assumed to have enough disk space for live-build.
- [ ] Implement a GitHub-compatible signed APT repository and release publishing route.
- [x] Debian package foundation and desktop/security validation scripts are committed.
- [x] Update system documentation and release-control checklists are committed.
- [x] Add a signed APT repository builder and ISO trust-anchor bootstrap in source.
- [ ] Implement GitHub-compatible publishing, provision protected signing secrets, publish the first signed release and verify an installed-system upgrade.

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
- Latest CI reliability and package-validation changes are committed directly to GitHub `main`.
- No successful GitHub Actions validation/package run has yet been verified. The current GitHub workflow does not build an ISO. No disposable-VM, installer or physical hardware qualification is being claimed.

## CI and runner qualification

- The GitHub workflow separates source validation and Debian package construction from the still-unimplemented ISO build/release job.
- The current GitHub workflow builds and validates the Debian package but does not yet build or publish an ISO.
- ISO build automation must verify at least 32 GiB of workspace capacity, mount/device-node support, `dpkg --audit`, `apt-get check`, boot catalog integrity and every SquashFS block before publishing.
- A release artifact store and SHA256 manifest must be configured before any ISO is distributed.
- Runner capability checks are early diagnostics, not proof that a complete ISO build will succeed.

## Owner testing policy

- Mark physical laptop, Live USB, Wi-Fi/Bluetooth, battery, suspend/resume, graphics and dual-boot tests **AWAITING RESULT** until the owner can run them.
- Mark absent features, incomplete integrations, missing signing infrastructure and missing automation **MISSING**.
- Do not ask the owner to test a feature that is marked MISSING.
- Do not mark any item complete without a test result or verifiable build evidence.

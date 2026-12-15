# Repository and Development Status

This is the release-control checklist for repository workflow. Status distinguishes source/configuration work from verified build and runtime qualification.

## Repository foundation

- [x] Private source repository established: `Isaacog12/zenova-os`
- [x] Zenova development merged into `main` with owner approval so the connected GitLab pipeline can run.
- [x] GitLab CI/CD is the primary validation and ISO build route.
- [x] GitHub Actions are not required for the project build or release.
- [ ] Verify GitLab `main` has mirrored the latest GitHub `main` commit before running CI; the GitHub Actions sync workflow has been removed because Actions are billing-locked; GitLab pull mirroring or a direct GitLab push must carry the commits.
- [x] Debian package foundation and desktop/security validation scripts are committed.
- [x] Update system documentation and release-control checklists are committed.
- [x] Add GitLab Pages signed APT publishing and ISO trust-anchor bootstrap in source.
- [ ] Provision protected signing variables, enable public Pages access, publish the first signed release and verify an installed-system upgrade.

## Development and release gates

- [ ] [AWAITING RESULT] Obtain a successful GitLab validation pipeline on `main`.
- [ ] [AWAITING RESULT] Obtain a successful ISO build and verify its SHA-256 checksum.
- [ ] [AWAITING RESULT] Boot the generated ISO in a disposable virtual machine.
- [ ] [AWAITING RESULT — requires manual laptop/USB access] Test Live USB on physical hardware across supported hardware profiles.
- [ ] [AWAITING RESULT] Test the installer against disposable virtual disks, including UEFI, BIOS where practical, and dual-boot scenarios.
- [ ] [AWAITING RESULT] Review the build artifact and qualification evidence before publishing a release.

## Current repository snapshot

- Repository: `Isaacog12/zenova-os` (private)
- Connected build branch: `main`
- Merge commit for the approved desktop implementation: `18e9660a69479605869e1a878dee98d0edc67d9a`
- GitLab CI configuration: `.gitlab-ci.yml`
- Latest CI reliability and runner preflight changes are committed directly to `main` so the connected GitLab pipeline can consume them.
- No successful GitLab pipeline has yet been verified for the latest updater/package commits. The earlier ISO build predates the new package-installation and update-source wiring. No disposable-VM, installer or physical hardware qualification has been verified.

## CI and runner qualification

- The pipeline separates validation from ISO construction; the ISO job starts only after validation passes.
- The configured runner tag is `saas-linux-small-amd64`.
- The build now performs a private mount/unmount capability preflight before live-build bootstrap, checks device-node access on the build workspace, and checks the generated chroot's writable `/dev/null` before package configuration.
- The ISO is uploaded to GitLab's Generic Package Registry rather than placed inside the size-limited job-artifact archive. The build now also installs a versioned `zenova-desktop` Debian package into the image so APT can upgrade Zenova-owned user-space files.
- Runner capability checks are early diagnostics, not proof that a complete ISO build will succeed.
- GitLab account availability, runner execution, disk space, package resolution and registry permissions must be confirmed by the actual pipeline.

## Owner testing policy

- Mark physical laptop, Live USB, Wi-Fi/Bluetooth, battery, suspend/resume, graphics and dual-boot tests **AWAITING RESULT** until the owner can run them.
- Mark absent features, incomplete integrations, missing signing infrastructure and missing automation **MISSING**.
- Do not ask the owner to test a feature that is marked MISSING.
- Do not mark any item complete without a test result or verifiable build evidence.

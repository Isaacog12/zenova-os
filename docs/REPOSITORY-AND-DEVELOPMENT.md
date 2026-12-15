# Repository and Development Status

This is the release-control checklist for repository workflow. Status distinguishes source/configuration work from verified build and runtime qualification.

## Repository foundation

- [x] Private source repository established: `Isaacog12/zenova-os`
- [x] Development branch established: `feature/zenova-desktop-experience`
- [x] Draft pull request established: PR #1, targeting `main`
- [x] GitLab CI configuration corrections committed (GitLab pipeline is not the active validation route)
- [x] Polkit authentication-agent path correction committed
- [x] First-run wizard implementation committed (source-level; runtime validation pending)
- [x] Update Manager prototype committed (source-level; runtime validation pending)
- [x] Debian package foundation committed
- [x] Update system documentation committed
- [x] Zenova APT repository created
- [x] APT repository initialized with security documentation
- [ ] Configure the official signing key, publish signed repository metadata and activate the updater's Zenova source

## Development and release gates

- [x] Keep ongoing development on `feature/zenova-desktop-experience`; do not commit feature work to `main`
- [ ] [AWAITING RESULT] Obtain a successful validation workflow run. Latest observed Actions runs were `startup_failure` with zero jobs and reference a deleted legacy workflow ID; the active workflow has not been proven to execute.
- [ ] [AWAITING RESULT] Obtain a successful ISO build artifact and verify its SHA-256 checksum
- [ ] [AWAITING RESULT] Boot the generated ISO in a disposable virtual machine
- [ ] [AWAITING RESULT — requires manual laptop/USB access] Test Live USB on physical hardware across supported hardware profiles
- [ ] [AWAITING RESULT] Test the installer against disposable virtual disks, including UEFI, BIOS where practical, and dual-boot scenarios
- [ ] [AWAITING RESULT] Review the complete PR diff, CI results, build artifact and qualification evidence before merging
- [ ] Merge only after explicit project-owner approval and completion of the required qualification gates

## Current verified repository snapshot

- Repository: `Isaacog12/zenova-os` (private)
- Development branch: `feature/zenova-desktop-experience`
- Base branch: `main`
- Main baseline at last comparison: `0e192fef7f08247dd9a035da6bc62df23e8461c4`
- Comparison at last review: feature branch 422 commits ahead, 0 behind
- Pull request: #1, open and draft
- Latest inspected feature head: `ca94000778da8e631d98c0b6f34e8b040cd3d6d7`
- Active workflow definitions found: `.github/workflows/zenova-ci.yml` and `.github/workflows/build-live-image.yml`
- Important distinction: recent run records labelled `BuildFailed` are attached to a deleted workflow ID and have no jobs. They do not show that the current validation steps ran and failed. A fresh run from the active workflow is still required.
- No successful current-branch CI run, current ISO artifact, disposable-VM test report, installer qualification report or physical hardware qualification has been verified.

## Merge policy

Do not merge PR #1 automatically. The branch is intentionally kept separate from `main`. The project owner must review and approve the final diff after CI, ISO, VM, installer and physical-device qualification evidence is available.


## GitLab pipeline decision — 2026-12-15

**Status: BLOCKED / NOT VERIFIED. Do not assume GitLab will pass.**

- The previously reported GitLab billing/account lock may prevent any pipeline from starting; current account status has not been independently confirmed.
- If the account is usable, the current ISO job still depends on device-node access and mount capabilities. The `/work` workaround and `/dev/null` preflight detect some restrictions but cannot grant missing runner privileges.
- The ISO upload has been moved out of the size-limited job-artifact archive to the Generic Package Registry to mitigate the prior HTTP 413. Registry availability and job-token permission still require a real pipeline test.
- Therefore, the current pipeline should be treated as likely to remain blocked or fail until the account/runner and registry prerequisites are confirmed. No successful GitLab run has been recorded.

## Owner testing policy

- Mark physical laptop, Live USB, Wi-Fi/Bluetooth, battery, suspend/resume, graphics and dual-boot tests **AWAITING RESULT** until the owner can run them.
- Mark absent features, incomplete integrations, missing signing infrastructure and missing automation **MISSING**.
- Do not ask the owner to test a feature that is marked MISSING.
- Do not mark any item complete without a test result or verifiable build evidence.

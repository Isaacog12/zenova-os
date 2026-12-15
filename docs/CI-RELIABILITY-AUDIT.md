# CI Reliability Audit

Audit date: 2026-12-15

This audit separates source inspection from a successful CI execution. GitHub Actions is now the intended validation route. The newly added workflow is active, but no successful run has yet been verified; this document does not certify a build.

## Confirmed pipeline protections

- GitLab validation and ISO build are separate stages; the ISO stage depends on successful validation.
- The retired GitLab pipeline uploaded the ISO to its Generic Package Registry; this is historical and is no longer the active release path.
- The legacy GitLab build used `/work` to avoid a possible `nodev` workspace. The current GitHub script builds from the checked-out workspace after checking mount/device capabilities.
- The pipeline probes whether a copied `/dev/null` device node can be used on `/work` before starting live-build.
- The runner diagnostic now checks that the generated live-build chroot has a writable character-device `/dev/null` before `lb chroot`. It fails early with a direct error instead of allowing package post-install scripts to produce a long series of misleading dpkg failures.
- The current GitHub workflow retains the ISO and checksum manifest as a workflow artifact; it does not use GitLab package registry.

## Corrections made during this audit

- The Debian package builder previously copied helper programs into `/usr/bin` with mode 0644. It now installs those helpers with mode 0755 so the packaged commands are executable.
- The live-build runner diagnostic now treats a missing, non-character or unwritable chroot `/dev/null` as a hard preflight failure.

## Package and configuration review

- The base and desktop package lists target Debian 13 (Trixie) and include the `non-free-firmware` archive component.
- The reviewed firmware, GTK4 layer-shell introspection and GNOME Software plugin package names are present in Debian Trixie package metadata.
- The GitHub Actions workflow is configured to check shell syntax, desktop/security validation scripts, Python compilation, copied installer-source consistency, Debian package construction and unit tests. Its first successful run is still pending.
- The current GitHub ISO job uses a self-hosted Linux x86-64 runner labelled `zenova-iso`; this avoids relying on the 14 GB SSD standard private-repository runner, which is below the project's 32 GiB free-space requirement.
- The build preflight requires 32 GiB free on the `/work` filesystem and checks mount/device-node capabilities before live-build.
- After `lb chroot`, the pipeline runs `dpkg --audit` and `apt-get check`, then checks the Calamares, wlgreet, Zenova Live Welcome, updater migration and power-menu files.
- After `lb binary`, `scripts/validate-live-iso.sh` checks the El Torito boot catalog, extracts the actual `live/filesystem.squashfs`, runs `unsquashfs -t` over all SquashFS blocks, and checks the required installer/greeter/updater files.
- The ISO SHA256 manifest is uploaded alongside the ISO as a GitHub Actions artifact.

## Still unverified / external blockers

- No successful GitHub Actions run has yet been verified for the current `main` branch. The workflow is active, but the repository's legacy deleted `BuildFailed` workflow continues to report `startup_failure` with zero jobs.
- GitHub Actions now defines an on-demand/tag-triggered ISO job using `scripts/build-zenova-iso.sh` on a self-hosted `zenova-iso` runner. The runner must be registered by the repository owner; its real execution remains unverified.
- A signed APT repository publishing path remains separate; it is not required for ISO construction because the Zenova desktop package is built locally and installed from `config/packages.chroot`. The ISO artifact path is now defined in GitHub Actions.
- No successful current-main ISO workflow run or resulting ISO is being claimed yet. The build script and integrity gate are committed, but execution remains unverified.
- GitHub Actions has a newly added active workflow, but the observed push runs are still associated with the deleted legacy `BuildFailed` workflow and create zero jobs. The new workflow has not yet produced a verifiable run.

## Release rule

Do not mark CI, ISO build, installer, security or hardware qualification complete until the corresponding current-branch run or test report succeeds. The approved desktop implementation is already on `main`; future changes should still be reviewed and tested before release.


## Previous GitLab pipeline assessment — 2026-12-15

The old GitLab project is being retired by the project owner. Its runner and Pages configuration should not be treated as the active release path.

**Current decision: NO-GO / BLOCKED / NOT VERIFIED.** It is not safe to tell the project owner that GitLab will pass.

1. The previously reported billing-related GitLab account lock can prevent pipeline execution. The account's current status has not been checked from inside GitLab.
2. The ISO build now uses the documented 50 GB `saas-linux-medium-amd64` runner; validation and Pages jobs stay on the 30 GB small runner. The 32 GiB preflight and private mount/device checks provide early evidence, not a guarantee that the full live-build process will succeed.
3. The HTTP 413 mitigation is in place by uploading the ISO to the Generic Package Registry, but this depends on registry enablement and job-token package-write permission.
4. There is no successful current-branch GitLab pipeline evidence. Treat the pipeline as likely to remain blocked/fail until a real run proves otherwise.

The previous GitLab HTTP 413 and `/dev/null` notes above describe the retired pipeline. The current GitHub build script runs an explicit mount/device preflight, checks the generated chroot's `/dev/null`, verifies package configuration with `dpkg --audit` and `apt-get check`, and then validates the complete ISO data area plus every embedded SquashFS block before upload. These source-level gates are committed; no successful execution is claimed yet.

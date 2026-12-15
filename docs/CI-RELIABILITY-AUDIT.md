# CI Reliability Audit

Audit date: 2026-12-15

This audit separates source inspection from a successful CI execution. It does not certify a build until the GitLab pipeline completes on the actual runner.

## Confirmed pipeline protections

- GitLab validation and ISO build are separate stages; the ISO stage depends on successful validation.
- The ISO is uploaded to the Generic Package Registry. The GitLab job artifact contains only the checksum manifest and a small download-location text file, avoiding the previous oversized ISO job-artifact upload (HTTP 413).
- The build is extracted to `/work` rather than the runner's `/builds` workspace, because the latter may be mounted with `nodev`.
- The pipeline probes whether a copied `/dev/null` device node can be used on `/work` before starting live-build.
- The runner diagnostic now checks that the generated live-build chroot has a writable character-device `/dev/null` before `lb chroot`. It fails early with a direct error instead of allowing package post-install scripts to produce a long series of misleading dpkg failures.
- The ISO upload uses the GitLab job token and Generic Package Registry rather than the size-limited job-artifact archive.

## Corrections made during this audit

- The Debian package builder previously copied helper programs into `/usr/bin` with mode 0644. It now installs those helpers with mode 0755 so the packaged commands are executable.
- The live-build runner diagnostic now treats a missing, non-character or unwritable chroot `/dev/null` as a hard preflight failure.

## Package and configuration review

- The base and desktop package lists target Debian 13 (Trixie) and include the `non-free-firmware` archive component.
- The reviewed firmware, GTK4 layer-shell introspection and GNOME Software plugin package names are present in Debian Trixie package metadata.
- The GitLab validation job checks shell syntax, desktop/security validation scripts, Python compilation, copied installer-source consistency, Debian package construction and unit tests before ISO construction.
- The ISO job now uses the 50 GB `saas-linux-medium-amd64` runner. The 30 GB small runner is retained for validation and Pages publishing.
- The build preflight requires 32 GiB free on the `/work` filesystem and checks mount/device-node capabilities before live-build.
- After `lb chroot`, the pipeline runs `dpkg --audit` and `apt-get check`, then checks the Calamares, gtkgreet, Zenova Live Welcome, updater migration and power-menu files.
- After `lb binary`, `scripts/validate-live-iso.sh` checks the El Torito boot catalog, extracts the actual `live/filesystem.squashfs`, runs `unsquashfs -t` over all SquashFS blocks, and checks the required installer/greeter/updater files.
- The ISO SHA256 manifest is uploaded alongside the ISO in the Generic Package Registry so the downloaded ISO can be verified.

## Still unverified / external blockers

- No successful GitLab pipeline run has yet been verified for the current `main` branch. The GitLab account/runner must be accessible to execute the pipeline.
- The ISO build now requests GitLab's `saas-linux-medium-amd64` hosted runner (50 GB storage); validation and Pages publishing still use the small runner. GitLab documents hosted `saas-linux-*` runners as privileged for Docker-in-Docker, but this does not prove that every required mount/device operation works in this particular job. The pipeline performs an actual private mount/unmount probe before `lb bootstrap`, then checks the generated chroot's writable `/dev/null` before `lb chroot`.
- Generic Package Registry upload depends on the project's package registry being enabled and the CI job token being permitted to publish packages.
- No successful current-main pipeline after the latest changes has been verified. No resulting ISO, successful checksum verification, QEMU boot, installer test or physical USB qualification is being claimed.
- GitHub Actions currently reports a `startup_failure` run associated with a deleted legacy workflow named `BuildFailed`, with zero jobs. This is a workflow-dispatch/integration problem, not a failed test result from the active `.github/workflows/zenova-ci.yml` workflow.

## Release rule

Do not mark CI, ISO build, installer, security or hardware qualification complete until the corresponding current-branch run or test report succeeds. The approved desktop implementation is already on `main`; future changes should still be reviewed and tested before release.


## Explicit GitLab go/no-go assessment — 2026-12-15

**Current decision: NO-GO / BLOCKED / NOT VERIFIED.** It is not safe to tell the project owner that GitLab will pass.

1. The previously reported billing-related GitLab account lock can prevent pipeline execution. The account's current status has not been checked from inside GitLab.
2. The ISO build now uses the documented 50 GB `saas-linux-medium-amd64` runner; validation and Pages jobs stay on the 30 GB small runner. The 32 GiB preflight and private mount/device checks provide early evidence, not a guarantee that the full live-build process will succeed.
3. The HTTP 413 mitigation is in place by uploading the ISO to the Generic Package Registry, but this depends on registry enablement and job-token package-write permission.
4. There is no successful current-branch GitLab pipeline evidence. Treat the pipeline as likely to remain blocked/fail until a real run proves otherwise.

The 413 issue has a mitigation, not a verified resolution. The `/dev/null` issue has earlier detection, not a guaranteed runner fix. Package installation and the full ISO build remain unverified. The new SquashFS integrity gate should prevent an internally corrupt live filesystem from being published, but it has not yet been observed passing on a real pipeline run.

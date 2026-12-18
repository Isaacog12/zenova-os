# Phone-only development and remote builds

The GitHub repository can be edited and reviewed from a mobile browser.
Documentation, source review and test authoring do not require a local Linux
machine. Building an ISO and booting it in QEMU require a suitable remote
Linux runner or a local Linux host.

## Active development branch

The active branch is the value of `ZENOVA_BRANCH` in `.zenova-ci.env`.
At the current audit snapshot this is `test-2-copy`. Do not push development
work to `main` or the original `test-2` branch.

## GitHub Actions

The **Zenova staged acceptance pipeline** has two separate paths:

- A push to matching source paths runs the fast source-validation job.
- The ISO build is started manually with **Actions → Zenova staged
  acceptance pipeline → Run workflow**, selecting `test-2-copy`.

The QEMU acceptance workflow is also manual. It requires the numeric run ID
of a successful ISO build from the same repository, branch and exact commit.
It downloads that artifact, verifies its SHA-256, creates a separate
acceptance-only ISO overlay, and runs the disposable-disk QEMU suite.

A failed workflow with no job steps or logs is a runner/startup failure, not
a source-validation result. Check job steps and downloadable logs before
changing source code in response to such a failure.

## GitLab CI mirror

GitLab can run the `.gitlab-ci.yml` pipeline on the mirrored
`test-2-copy` branch. Its `lint-and-validate` stage runs first; the
`build-iso` stage follows automatically when validation succeeds. The
project branch must be synchronized with the exact GitHub source commit.
Check the branch SHA before using a GitLab result as evidence for GitHub code.

GitLab shared-runner availability and permissions for chroot mounts, loop
devices and filesystem operations depend on the runner configuration. The
project YAML cannot establish that the runner has those capabilities.

## Current audit boundary

At this audit snapshot, GitHub branch `test-2-copy` contains the source fixes
and documentation reconciliation, but the new head has not completed source
validation or an ISO build. The GitLab mirror is still behind and its project
was reported as marked for deletion. Restore or recreate the GitLab project
before relying on it as the active mirror.

## Test safety

A passing source-validation job proves only the configured static checks and
unit tests. A successful ISO build proves an image was produced and audited.
Neither result proves that the ISO boots or that the installer safely
modifies a disk. Boot and installation acceptance must use disposable QEMU
virtual disks. Never test the installer against a physical laptop disk.


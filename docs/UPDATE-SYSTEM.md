# Zenova Update System

## Intended behavior

Zenova is installed once. Routine Zenova desktop/application changes and supported Debian security updates arrive through signed APT packages. The graphical updater refreshes repository metadata, displays the proposed package plan, and waits for explicit user approval before installing anything.

An ISO remains necessary for fresh installation, recovery, kernel/boot architecture changes that cannot be safely delivered as packages, and major migrations.

## Current delivery architecture

- GitHub `Isaacog12/zenova-os` is the canonical source repository.
- GitLab CI is the active validation and ISO build service. GitHub Actions workflows are retained as a fallback, but they are not the active service while GitHub Actions execution is blocked by the account billing restriction.
- `.gitlab-ci.yml` runs validation first, builds the ISO second, and publishes the signed APT archive only in the final stage of a version-tag pipeline.
- The ISO build embeds the verified public key and HTTPS APT source. It does not require the public archive to exist before the first build; the release job publishes the archive only after the ISO build and integrity checks succeed.
- A version tag matching `vX.Y.Z` builds the matching `zenova-desktop` package, signs APT Release/InRelease metadata, verifies the signature and checksum manifest, then pushes the static archive to the `gh-pages` branch of the separate public `Isaacog12/zenova-apt` repository.
- The large ISO and its SHA256 manifest are stored in the GitLab Generic Package Registry, not the size-limited job-artifact archive.
- The public APT endpoint is `https://isaacog12.github.io/zenova-apt/apt`. It must be enabled and publicly readable for installed devices to retrieve updates without a GitHub login. The source repository itself can remain private; the package archive and its contents are public.
- Installed devices trust only the Zenova archive key in a dedicated keyring through `signed-by=`. APT signature verification remains enabled; no `trusted=yes` or unsigned repository fallback is used.
- `config/includes.chroot/usr/lib/zenova/update_manager.py` refreshes APT metadata, previews upgrades, then installs only package names in the reviewed plan. It uses `--only-upgrade` and `--no-remove` to avoid silently adding new packages or removing installed packages.
- The user-session notification timer checks cached APT metadata every six hours and never installs packages. Debian's normal APT maintenance timers refresh repository metadata.
- The updater requires administrator authentication for repository refresh and installation. It never silently installs updates.

## One-time GitHub configuration

In the public `Isaacog12/zenova-apt` repository:

1. Enable GitHub Pages.
2. Select **Deploy from a branch**, branch `gh-pages`, folder `/ (root)`.
3. Confirm that the repository is public and the Pages endpoint is publicly readable over HTTPS.

The private `zenova-os` source repository does not need GitHub Pages.

## One-time GitLab CI/CD configuration

After importing the reviewed GitHub source branch into GitLab, open **Settings → CI/CD → Variables** in the GitLab `zenova-os` project.

Add these variables:

| Variable | Required for | Notes |
|---|---|---|
| `ZENOVA_APT_PUBLIC_KEY_B64` | Validation/build | Base64-encoded ASCII-armored public signing key. Public data, but keep it protected for release consistency. |
| `ZENOVA_APT_SIGNING_FINGERPRINT` | Validation/build and release | Full primary-key fingerprint. |
| `ZENOVA_APT_SIGNING_KEY_B64` | Version-tag publish only | Base64-encoded ASCII-armored private signing key. Secret. |
| `ZENOVA_APT_SIGNING_KEY_PASSPHRASE` | Version-tag publish only | Private-key passphrase. Secret. |
| `ZENOVA_APT_DEPLOY_TOKEN` | Version-tag publish only | Fine-grained GitHub token scoped only to `Isaacog12/zenova-apt`, with Contents read/write and Metadata read-only. Secret. |

For private signing material and the deployment token, enable **Masked** and **Protected**. Protect release tags matching `v*` so protected variables are available only to authorized release pipelines. Do not put tokens or private keys in repository files or URLs.

The public repository URL is defined in `.gitlab-ci.yml` as `ZENOVA_APT_REPOSITORY_URL`. It can be overridden with a GitLab CI/CD variable if the archive host changes.

The `ZENOVA_APT_DEPLOY_TOKEN` used by GitLab is separate from the read-only `ZENOVA_GITLAB_MIRROR` token. Do not reuse the read-only source-mirror token for deployment.

## Release sequence

1. Complete the source review on GitHub `main` and record the exact commit SHA.
2. Import or synchronize that exact `main` commit into GitLab and verify its SHA matches GitHub.
3. Run the complete validation and ISO build pipeline.
4. Require ISO media validation, strict full SquashFS testing and SHA256 verification to pass.
5. Protect and create a version tag such as `v0.1.1`.
6. GitLab rebuilds the versioned package, signs the stable APT archive and pushes it to the public `zenova-apt` repository.
7. The publish job waits for the GitHub Pages endpoint to serve the new `InRelease` file and verifies its signature with the matching public key.
8. Confirm the public endpoint is reachable before distributing the ISO.

A failed ISO build prevents the publish stage from starting. A failed signing, GitHub push or remote signature check fails the release pipeline. Do not distribute an ISO from a failed release pipeline.

## One-time setup for an already-installed earlier ISO

An installation created from an older ISO may not yet contain the Zenova APT keyring or source. After the first signed Pages release is published, use the confirmed repository URL and fingerprint to bootstrap it once:

```bash
sudo bash scripts/bootstrap-zenova-updates.sh \
  https://isaacog12.github.io/zenova-apt/apt \
  <FULL_KEY_FINGERPRINT>
```

The bootstrap downloads the public key over HTTPS, checks its fingerprint before trusting it, configures APT with `signed-by=`, refreshes signed metadata and installs the current `zenova-desktop` package. Do not run it until Pages is live and the fingerprint has been independently confirmed. New tagged ISOs embed the key and source during their build and do not need this manual step.

## What package updates can deliver

The `zenova-desktop` package includes Zenova-owned user-space modules, command wrappers, application launchers, user services, themes, wallpapers, brand assets, first-run entry points, and selected package-managed configuration files. New dependencies declared by the package can be installed by APT.

Kernel, firmware and hardware enablement packages already installed from Debian's signed repositories can receive normal Debian updates. A change to the kernel flavour, bootloader, live-build configuration, Calamares partitioning workflow, early-boot services or installer image still needs a new ISO or a separately designed migration.

Major OS upgrades, bootloader rollback and filesystem migrations must not be advertised as routine updater features until a tested recovery strategy exists.

## Security and data preservation

- Keep private signing keys outside Git, release artifacts, packages and ISO files.
- Publish only over HTTPS with signed Release/InRelease metadata.
- Verify the key fingerprint before trusting the public key.
- Define key backup, expiry, rotation, revocation and emergency replacement.
- Require a successful validation and ISO build before publishing.
- Preserve user data and local configuration. Dpkg conffiles retain local edits.
- Do not execute downloaded shell scripts or unsigned manifests as root.
- Do not claim rollback support until a snapshot/recovery restore procedure is implemented and verified.
- Rotate the development signing key and passphrase before the first public release. The bootstrap signing passphrase was exposed during development and must not be treated as production-safe.

## Current limitations

- GitHub Pages must still be enabled manually on the public `zenova-apt` repository.
- GitLab CI/CD variables must be configured after the GitLab import.
- A release tag has not yet been published with rotated production signing material.
- End-to-end installation and upgrade from an already-installed Zenova system have not yet been verified.
- The updater does not yet provide selectable stable/beta channels, package-by-package checkboxes, major-version migration, or transactional rollback.
- A new ISO is still required for kernel/bootloader/installer architecture changes.
- The GitHub Actions release workflow remains as a fallback, but the GitLab pipeline is the active release path for the current billing-constrained setup.

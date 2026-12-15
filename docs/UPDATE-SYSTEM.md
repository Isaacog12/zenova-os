# Zenova Update System

## Intended behavior

Zenova is installed once. Routine Zenova desktop/application changes and supported Debian security updates arrive through signed APT packages. The graphical updater refreshes repository metadata, displays the proposed package plan, and waits for explicit user approval before installing anything.

An ISO remains necessary for fresh installation, recovery, kernel/boot architecture changes that cannot be safely delivered as packages, and major migrations.

## Implemented delivery path

- `.github/workflows/release.yml` runs only for version tags matching `v*`.
- It validates the tag as a Debian package version, verifies the configured public-key fingerprint, embeds the public key and HTTPS APT source into the package, builds the versioned `zenova-desktop` Debian package, signs APT Release/InRelease metadata, validates the signed repository, and publishes the static archive to the `gh-pages` branch of the separate public `Isaacog12/zenova-apt` repository.
- The workflow also creates a GitHub Release containing the versioned `.deb`, public key and checksum manifest.
- The APT endpoint is `https://isaacog12.github.io/zenova-apt/apt`. It must be enabled and publicly readable for installed devices to retrieve updates without a GitHub login. The source repository itself can remain private; the package archive and its contents are public.
- Installed devices trust only the Zenova archive key in a dedicated keyring through `signed-by=`. APT signature verification remains enabled; no `trusted=yes` or unsigned repository fallback is used.
- `config/includes.chroot/usr/lib/zenova/update_manager.py` refreshes APT metadata, previews upgrades, then installs only the package names in the reviewed plan. It uses `--only-upgrade` and `--no-remove` to avoid silently adding new packages or removing installed packages.
- The user-session notification timer checks cached APT metadata every six hours and never installs packages. Debian's normal APT maintenance timers refresh repository metadata.
- The updater requires administrator authentication for repository refresh and installation. It never silently installs updates.

## One-time GitHub configuration required

In the GitHub repository settings:

1. In the public `Isaacog12/zenova-apt` repository, enable GitHub Pages and select **Deploy from a branch**, branch `gh-pages`, folder `/ (root)`. The private `zenova-os` source repository does not need Pages.
2. In `zenova-os` Actions secrets, add `ZENOVA_APT_DEPLOY_TOKEN`: a fine-grained token scoped only to `Isaacog12/zenova-apt` with Contents read/write permission.
3. Add these GitHub Actions secrets:
   - `ZENOVA_APT_SIGNING_KEY_B64`: base64-encoded ASCII-armored private signing key.
   - `ZENOVA_APT_SIGNING_KEY_PASSPHRASE`: private-key passphrase.
   - `ZENOVA_APT_SIGNING_FINGERPRINT`: full primary-key fingerprint.
   - `ZENOVA_APT_PUBLIC_KEY_B64`: base64-encoded ASCII-armored public key.
   - `ZENOVA_APT_DEPLOY_TOKEN`: fine-grained token scoped to `zenova-apt` with Contents read/write permission.
4. Generate the key on a trusted machine using `scripts/generate-zenova-apt-signing-key.sh`. Back up the private key and passphrase offline. Never commit either one or paste them into chat.
5. Protect version tags and restrict who can create them. A tag such as `v0.1.1` triggers the signed package release.
6. Confirm that the Pages site is reachable over HTTPS and that `/apt/dists/stable/InRelease` is present and verifies against the published public key before installing a release on a laptop.

The workflow fails closed if signing secrets are missing or the public key does not match the configured fingerprint. Publishing also fails if the deployment token cannot write to the separate archive repository. It cannot create the production signing key or enable GitHub Pages on the repository owner's behalf.

## One-time setup for an already-installed earlier ISO

An installation created from an older ISO may not yet contain the Zenova APT
keyring or source. After the first signed Pages release is published, use the
confirmed repository URL and fingerprint to bootstrap it once:

```bash
sudo bash scripts/bootstrap-zenova-updates.sh \
  https://isaacog12.github.io/zenova-apt/apt \
  <FULL_KEY_FINGERPRINT>
```

The bootstrap downloads the public key over HTTPS, checks its fingerprint
before trusting it, configures APT with `signed-by=`, refreshes signed metadata
and installs the current `zenova-desktop` package. Do not run it until Pages
is live and the fingerprint has been independently confirmed. New tagged ISOs
embed the key and source during their build and do not need this manual step.

## What package updates can deliver

The `zenova-desktop` package includes Zenova-owned user-space modules, command wrappers, application launchers, user services, themes, wallpapers, brand assets, first-run entry points, and selected package-managed configuration files. New dependencies declared by the package can be installed by APT.

Kernel, firmware and hardware enablement packages already installed from Debian's signed repositories can receive normal Debian updates. A change to the kernel flavour, bootloader, live-build configuration, Calamares partitioning workflow, early-boot services or installer image still needs a new ISO or a separately designed migration.

Major OS upgrades, bootloader rollback and filesystem migrations must not be advertised as routine updater features until a tested recovery strategy exists.

## Security and data preservation

- Keep private signing keys outside Git, release artifacts, packages and ISO files.
- Publish only over HTTPS with signed Release/InRelease metadata.
- Verify the key fingerprint before trusting the public key.
- Define key backup, expiry, rotation, revocation and emergency replacement.
- Require a successful build/release pipeline before publishing.
- Preserve user data and local configuration. Dpkg conffiles retain local edits.
- Do not execute downloaded shell scripts or unsigned manifests as root.
- Do not claim rollback support until a snapshot/recovery restore procedure is implemented and verified.

## Current limitations

- Pages deployment, public archive reachability and the first signed release still require repository-owner configuration and signing secrets.
- A release tag has not yet been published with production signing material.
- End-to-end installation and upgrade from an already-installed Zenova system have not yet been verified.
- The updater does not yet provide selectable stable/beta channels, package-by-package checkboxes, major-version migration, or transactional rollback.
- A new ISO is still required for kernel/bootloader/installer architecture changes.

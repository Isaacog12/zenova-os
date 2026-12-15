# Zenova Update System

## Product behavior

A user should install Zenova once and receive routine Zenova desktop, application
and supported operating-system improvements through signed packages. A full ISO
remains available for fresh installations, recovery and major release migration;
it is not the normal delivery mechanism for routine fixes.

The updater must notify the user, show what will change, and wait for explicit
approval before installing updates.

## Update layers

1. **Zenova packages:** versioned Debian packages for Zenova-owned desktop
   components, utilities, themes, defaults and supported services.
2. **Base-system packages:** Debian security and maintenance updates from
   configured, signature-verified Debian repositories.
3. **Release metadata:** signed channel metadata describing supported Zenova
   versions, package versions, release notes, architecture and minimum upgrade
   requirements.
4. **Major releases:** separately qualified migrations with compatibility
   checks, user-data preservation and a tested recovery path.

## Current implementation

- GTK updater refreshes configured APT repositories through administrator
  authentication, simulates a conservative `apt-get upgrade`, displays the
  packages to be upgraded and waits for an explicit install action.
- The update notification user service checks cached APT metadata every six
  hours and displays a desktop notification. It does not install anything or
  refresh metadata with elevated privileges.
- The default timer can be disabled with
  `systemctl --user disable --now zenova-update-notify.timer`. Users can
  override its schedule with `systemctl --user edit zenova-update-notify.timer`.
- `scripts/build-zenova-deb.sh` builds the Zenova desktop package.
- `scripts/build-signed-apt-repository.sh` creates a Debian APT repository,
  signs Release metadata and fails closed unless an externally supplied key
  file, approved fingerprint and passphrase are present. It never generates
  or commits a signing key. Package pools are separated by stable/beta channel.

These are development foundations. The notification timer, updater and signed
repository builder have not yet passed end-to-end testing on an installed
Zenova system.

## Repository arrangement

- `Isaacog12/zenova-os`: private source and release engineering.
- `Isaacog12/zenova-apt`: public binary package and signed repository content.

The public repository is currently documentation only. A manual, tag-based
publishing workflow is staged on the private feature branch. It is not available
for dispatch until that workflow reaches the default branch, and it is not
activated until the `zenova-production` GitHub environment is configured with
required reviewers, the encrypted signing-key and passphrase secrets, its
approved fingerprint, and a narrowly scoped token that can write only to `Isaacog12/zenova-apt`.
GitHub Pages must also be configured to serve the public repository's
`gh-pages` branch from its root. None of those account-level settings has been
configured or verified here. No public keyring package or signed-by source
configuration is shipped yet. Do not add the repository to installed systems.

## User experience still required

- Display Zenova-specific release notes, package versions and restart notices.
- Stable and beta channels with a clear, user-controlled channel selection.
- Background notification preferences and a graphical update schedule.
- Show per-package selection and explain packages that cannot be upgraded.
- Major-version migration with compatibility checks and explicit consent.
- Clear retry, recovery and support diagnostics after failed updates.

## Security requirements

- Publish only over HTTPS with signed APT Release/InRelease metadata.
- Install the public key in a dedicated keyring and configure the source with
  `signed-by=`. Never use `trusted=yes` or disable signature checks.
- Keep private signing keys outside Git, the ISO, package artifacts and public
  repository. Use a protected signing environment or offline release process.
- Verify the imported signing key fingerprint against a separately approved
  value. Define expiry, rotation, revocation, backup and emergency replacement
  before production activation.
- Require a successful build/test pipeline and explicit release approval before
  publishing packages.
- Do not execute `git pull`, downloaded shell scripts, or unsigned manifests as
  root.

## Data preservation and recovery

- Keep user data in `/home` and preferences in versioned per-user config.
- Treat `/etc` configuration as package-managed configuration with migrations.
- Test upgrades from every supported release before publishing.
- Do not claim rollback support until a filesystem snapshot/recovery strategy
  and its restore procedure have been implemented and tested.
- Major OS upgrades remain disabled until a tested recovery path exists.

## Implementation status

- [x] Initial GTK updater with explicit install consent for configured APT packages.
- [x] Zenova desktop Debian package template and build script.
- [x] Fail-closed signed APT repository metadata builder (requires an external key).
- [x] Background cached-metadata check and desktop notification timer (not runtime tested).
- [ ] Build and inspect the package in a successful CI run.
- [x] Add a manual, release-tag-based APT publishing workflow for stable/beta channels (requires protected environment setup).
- [ ] Choose and provision the official repository hosting endpoint and configure GitHub Pages to serve gh-pages.
- [ ] Configure a required-reviewer production environment, deploy token scoped only to zenova-apt, encrypted signing-key and passphrase secrets, and approved fingerprint.
- [ ] Establish and document the production archive signing-key lifecycle.
- [ ] Publish the first signed release and verify it from a clean Debian Trixie amd64 environment.
- [ ] Ship the public key and signed-by APT source in a tested Zenova release.
- [ ] Implement stable/beta channels and signed Zenova release metadata.
- [ ] Extend the updater with release notes, package selection and restart information.
- [ ] Test notification preferences and graphical scheduling.
- [ ] Test package upgrade, user-data preservation, failed-update recovery and rollback.
- [ ] Implement and test a major-version migration mechanism.

No production repository URL or signing key is configured. The current updater
does not yet fetch Zenova project releases. Do not publish a release or configure
an installed machine against the public repository until the security and
end-to-end test gates above pass.

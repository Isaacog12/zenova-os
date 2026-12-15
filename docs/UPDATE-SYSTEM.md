# Zenova Update System

## Product behavior

A user should be able to install Zenova once and receive future Zenova desktop,
application and supported operating-system improvements without downloading a
new ISO for every release. A full ISO remains available for fresh installations,
recovery and major release migration; it is not the normal delivery mechanism
for routine fixes.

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

## User experience

- Check for updates in the background on a reasonable schedule.
- Notify the user when updates are available.
- Show package names, versions, release notes and restart requirements.
- Allow the user to install now or defer.
- Never silently install feature or major-release updates.
- Keep the selected release channel visible and user-controlled.
- Explain failures and provide a safe retry path.

## Security requirements

- Publish Zenova packages through an HTTPS Debian APT repository.
- Require APT signature verification using a dedicated Zenova archive keyring
  and a signed-by source entry. Never use trusted=yes or disable signature
  checks.
- Keep the repository signing private key out of Git and out of built images.
  Signing should use a protected release secret or an offline release process.
- Document key rotation, revocation and recovery before enabling the production
  repository.
- Validate release metadata and package compatibility before offering updates.
- Do not execute git pull, downloaded shell scripts, or unsigned manifests as
  root.

## Data preservation and recovery

- Keep user data in /home and user preferences in versioned per-user config.
- Treat /etc configuration as package-managed configuration with migrations.
- Test upgrades from every supported release before publishing.
- Do not claim rollback support until the target filesystem/snapshot strategy
  and recovery procedure have been implemented and tested.
- Major OS upgrades remain disabled until a tested recovery path exists.

## Implementation status

- [x] Initial GTK updater with an explicit install action for configured APT
  packages (prototype; not yet a Zenova release channel).
- [x] Initial zenova-desktop Debian package build script and package metadata.
- [ ] Build and inspect the package in CI.
- [ ] Add package versioning tied to Zenova releases.
- [ ] Choose and provision the official repository hosting endpoint.
- [ ] Generate and protect the production archive signing key.
- [ ] Publish signed APT metadata and Zenova packages.
- [ ] Add a signed release manifest and stable/beta channel policy.
- [ ] Extend the updater to show Zenova-specific release notes and updates.
- [ ] Add background checks and desktop notifications.
- [ ] Test user-data/config preservation and recovery before major upgrades.

The package build script is a development artifact. No production repository URL
or signing key is configured, and the current updater does not yet fetch Zenova
project releases.

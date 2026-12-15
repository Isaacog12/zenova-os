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

## Repository arrangement and release path

- `Isaacog12/zenova-os`: private source of truth and release engineering.
- `tife-gt/zenova-os`: GitLab CI build and release pipeline.
- GitLab Pages: public, static APT archive served from the Pages artifact at
  `/apt`. The project Pages URL must be enabled and publicly readable.
- Release publishing is performed by the GitLab `pages` job from a protected
  version tag. GitHub Actions is not part of the production release path.

The GitLab pipeline uses the 50 GB `saas-linux-medium-amd64` hosted runner
for ISO construction; the 30 GB small runner is reserved for validation and
repository publishing. The build preflight requires at least 32 GiB free in
the build workspace and the pipeline checks `dpkg --audit` plus
`apt-get check` after package installation, before SquashFS/ISO creation.

The GitLab pipeline now has a stable-only tag-based Pages publishing job in a
stage before ISO construction. It builds and tests the Zenova Debian package,
creates Packages/Release metadata, signs InRelease and Release.gpg, and deploys
the archive. The later ISO job waits for the published InRelease file and
verifies its signature before starting the expensive live-build process. It fails closed when the signing
secrets are missing. The ISO build now fails early unless the public key, repository URL and
approved fingerprint are configured. It then embeds the verified key and
signed-by source and installs the versioned Zenova desktop package into the
image. This prevents another large ISO from being produced without its updater
bootstrap.

### Required GitLab CI/CD variables

Configure these in the GitLab project's Settings -> CI/CD -> Variables:

- `ZENOVA_APT_SIGNING_KEY_B64`: base64-encoded ASCII-armored private archive
  key export. Protect it and mask it where GitLab's variable rules permit.
- `ZENOVA_APT_SIGNING_KEY_PASSPHRASE`: passphrase for the encrypted private
  key. Protect and mask it.
- `ZENOVA_APT_SIGNING_FINGERPRINT`: full primary-key fingerprint, with no
  spaces. This is not secret.
- `ZENOVA_APT_PUBLIC_KEY_B64`: base64-encoded ASCII-armored public key for
  embedding in newly built ISOs. This is public material.
- `ZENOVA_APT_REPOSITORY_URL`: the exact HTTPS GitLab Pages URL ending in
  `/apt`, for example the project's actual Pages URL plus `/apt`. Do not
  guess the URL; confirm it in GitLab Pages settings.

Protect the release tags (for example `v0.1.1`) and restrict who can create
them. The Pages job must run only after the protected tag is created. Keep the
private key outside both repositories, ISO contents, package artifacts and
public Pages output. The public key fingerprint must match the private key
fingerprint. Configure GitLab Pages to publish the `public/` artifact and
allow anonymous read access to the APT files; APT clients cannot use an
interactive GitLab login.

The source project remains private. GitLab Pages can expose the static APT archive publicly while the source project remains private; the Pages artifact contains the signed binary packages, repository metadata and public key, not the source tree. Keep Pages access set to Everyone only for the Pages site, not for repository visibility.

Important distribution trade-off: the current `zenova-desktop` package includes Python `.py` modules because that is how the desktop applications run. Anyone who can download the public package can extract and read those files, even though the GitHub/GitLab source repositories remain private. The archive does not publish the full repository, tests or CI configuration. If the application implementation itself must remain confidential, compile/package the Python modules or require authenticated package access before the first public release.

The public key must be generated and backed up by the project owner using a
secure offline process before the first release. This repository does not
contain a production signing key. Key expiry, rotation, revocation and
emergency replacement must be documented before stable production use.

### Reuse an already-downloaded Zenova ISO

An ISO built before the package-bootstrap changes contains the initial Zenova
desktop files, but it does not have the registered `zenova-desktop` package,
trusted archive key or active Zenova APT source. After the first signed Pages
release is live, an installation of that earlier ISO can be upgraded without
downloading another 1.6 GB image.

Use the exact Pages repository URL and independently confirmed fingerprint
from the GitLab project settings. Run these commands in the installed Zenova
system (not in a temporary Live USB session):

```bash
set -euo pipefail
REPO_URL="https://<confirmed-gitlab-pages-host>/<project>/apt"
EXPECTED_FINGERPRINT="<FULL_KEY_FINGERPRINT>"

curl --fail --show-error --location --proto '=https' --tlsv1.2 \
  "$REPO_URL/zenova-archive-keyring.asc" -o /tmp/zenova-archive-keyring.asc
ACTUAL_FINGERPRINT="$(gpg --batch --show-keys --with-colons --fingerprint /tmp/zenova-archive-keyring.asc |
  awk -F: '$1 == "fpr" { print toupper($10); exit }')"
EXPECTED_FINGERPRINT="$(printf '%s' "$EXPECTED_FINGERPRINT" | tr -d '[:space:]' | tr '[:lower:]' '[:upper:]')"
test -n "$ACTUAL_FINGERPRINT" && test "$ACTUAL_FINGERPRINT" = "$EXPECTED_FINGERPRINT"

sudo install -d -m 0755 /usr/share/keyrings /etc/apt/sources.list.d
sudo gpg --batch --yes --dearmor \
  --output /usr/share/keyrings/zenova-archive-keyring.gpg /tmp/zenova-archive-keyring.asc
sudo chmod 0644 /usr/share/keyrings/zenova-archive-keyring.gpg
echo "deb [arch=amd64 signed-by=/usr/share/keyrings/zenova-archive-keyring.gpg] $REPO_URL stable main" |
  sudo tee /etc/apt/sources.list.d/zenova.list >/dev/null

sudo apt-get update
sudo apt-get -o Dpkg::Options::=--force-confold install --no-install-recommends zenova-desktop
```

The fingerprint comparison happens before the key is trusted. APT then verifies
the signed InRelease metadata before installing the package. The install
command preserves existing local configuration files during this first
bootstrap. Review and approve the APT transaction when prompted. No new ISO is
needed for this one-time bootstrap. Do not proceed until the first signed
repository release is live and the fingerprint has been independently
confirmed.

### Provisioning the archive key

On a trusted Linux or WSL machine with GnuPG installed, run the repository's
key-generation helper from a clean working copy:

```bash
sudo apt-get update
sudo apt-get install -y gnupg
bash scripts/generate-zenova-apt-signing-key.sh
```

GnuPG prompts for a strong private-key passphrase. The helper creates a
private-key export, public-key export, base64 files and the full fingerprint
inside the ignored `zenova-signing-material/` directory. Back up the private
key and passphrase securely offline. Never commit or send the private key or
passphrase in chat.

Add GitLab CI/CD variables using the contents of those files:

- `ZENOVA_APT_SIGNING_KEY_B64` = `private-key.b64` (protected and masked).
- `ZENOVA_APT_SIGNING_KEY_PASSPHRASE` = the passphrase entered in GnuPG
  (protected and masked).
- `ZENOVA_APT_PUBLIC_KEY_B64` = `public-key.b64`.
- `ZENOVA_APT_SIGNING_FINGERPRINT` = `fingerprint.txt`.
- `ZENOVA_APT_REPOSITORY_URL` = the confirmed public Pages URL ending in
  `/apt`.

The Pages job publishes the stable archive first. The ISO job then waits for
`dists/stable/InRelease`, verifies it with the embedded public key, and only
then starts the expensive image build. If these settings are absent or the
archive cannot be verified, the ISO job fails rather than producing another
large image without a working update source.

### What a normal package update can deliver

The ISO pipeline now installs a baseline `zenova-desktop` package (version
`0.1.0~ci`) into the image, so the installed system has a registered dpkg
package that APT can upgrade. The `zenova-desktop` package builder discovers
and packages Zenova-owned
user-space Python modules and helper scripts, Zenova command wrappers,
application launchers, user systemd units, bundled wallpapers, brand icons,
first-run entry point, system defaults, and Zenova security/system policy
conffiles (APT policy, audit rules, firewall defaults, sysctl, sudoers and
resource limits). Dpkg preserves local administrator edits to these conffiles.
When provisioned, the package also carries the APT source and public keyring. This is the delivery route for normal desktop features,
Control Center changes, updater changes, wallpaper changes and other packaged
Zenova applications.

The following remain image/base-system or migration-level changes and must
not be promised as ordinary desktop package updates until separately packaged
and tested:

- Changes to the kernel flavor, boot integration, custom driver/firmware stack or hardware-support policy. Routine updates to already-installed Debian kernel, initramfs and firmware packages can arrive through the approved APT upgrade path.
- Live-build boot configuration, bootloader/GRUB, partition/installer
  configuration (including Calamares modules and disk-layout behavior),
  early-boot/live-session services, the Live Welcome environment and the
  installed-system greetd service wiring. These changes to the bootable Live
  USB require a new ISO. The greeter executable, wlgreet theme, wallpaper,
  desktop launcher and declared dependencies are in the updateable package,
  but an installed system must already have the Zenova greetd command wiring.
- Base-system configuration files owned by Debian packages (including the
  firewalld main config, default firewalld zone, auditd main config and
  zramswap defaults) are installed into the ISO but deliberately not claimed
  by the Zenova .deb. They need a separate drop-in/migration or a new ISO to
  change safely; packaging them as a second owner would cause dpkg file
  conflicts.
- Changes to the base Debian package profile that are not represented as package dependencies. New dependencies declared by the Zenova Debian package can be installed during its approved package upgrade.
- Existing users' copied `~/.config/labwc`, Waybar, Wofi and other skeleton
  settings. A versioned, additive migration now adds the power-menu module,
  styling, lock/power menu entries and power-key binding to existing Waybar and
  labwc configurations, preserving user choices and creating backups before
  edits. This is a narrow migration, not yet a general migration for every
  future desktop default or preference.
- Major-release migrations, filesystem layout changes and recovery environment
  changes.

Those changes need a new ISO or a separately designed, tested migration
package. The release process must identify them before publishing a release.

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
- [x] Add a GitLab tag-based Pages publishing job for signed APT archives (requires protected signing variables and Pages setup).
- [ ] Enable GitLab Pages for the project, confirm the public Pages URL, and configure anonymous APT access.
- [ ] Configure protected release tags and protected signing-key/passphrase variables plus the approved fingerprint.
- [ ] Generate and securely back up the production archive signing key; complete its expiry, rotation and revocation plan.
- [ ] Publish the first GitLab Pages signed release and verify it from a clean Debian Trixie amd64 environment.
- [ ] Ship the public key and signed-by APT source in a tested Zenova release.
- [ ] Add a separately tested beta channel and signed Zenova release metadata.
- [ ] Extend the updater with release notes, package selection and restart information.
- [ ] Test notification preferences and graphical scheduling.
- [ ] Test package upgrade, user-data preservation, failed-update recovery and rollback.
- [ ] Implement and test a major-version migration mechanism.

GitLab publishing and ISO trust-anchor bootstrap are implemented in source,
but the production Pages URL, signing key and CI/CD variables are not provisioned
or verified. The current updater can only see packages from APT sources already
configured on the machine. Do not claim Zenova project updates are active until
a signed package is published and verified from an installed system.

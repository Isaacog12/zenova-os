# Building Zenova development images

The active development branch is `test-2-copy`. Keep work off `main` and
the original `test-2` branch. The target is Debian 13 (Trixie), amd64,
with GNOME Shell + Mutter.

## Supported ISO build runner

**Build the ISO with GitHub Actions on a GitHub-hosted `ubuntu-latest` runner.**
The workflow uses `sudo` for Live-build, debootstrap, and chroot operations.
A GitHub-hosted Ubuntu runner provides a full VM with the root and kernel
capabilities needed to create device nodes and mount the chroot filesystems.

Do not use GitLab shared Kubernetes/Docker runners for the ISO build unless
the runner administrator has explicitly confirmed and tested all required
privileges: root execution, device-node access (including a functional
`/dev/null` and pseudo-terminals), and the ability to mount/bind-mount the
Live-build chroot filesystems. A project YAML setting cannot grant missing
kernel capabilities to a shared runner. GitLab remains suitable for source
validation; its pipeline no longer attempts the ISO build.

The GitHub Actions workflow is in
`.github/workflows/build-live-image.yml`. On pushes to `test-2-copy`, it
runs source validation and then builds the ISO on `ubuntu-latest`. The build
job installs Debian Trixie's `live-build` package
(`1:20250505+deb13u1`) from the official Debian repository. Do not use the
Ubuntu runner's older `live-build` package: it does not implement all the
Trixie configuration options used by `config/auto/config`. The workflow
checks that the required options are available before configuring the image.

It can also be started manually with **Actions → Zenova staged acceptance
pipeline → Run workflow**, selecting `test-2-copy`. When mirroring this
branch to another GitHub repository, mirror this workflow file as well; the
workflow runs in whichever repository receives the push.

## Local build instructions

Use a disposable Debian 13 x86-64 build VM with at least 8 GB RAM and 40 GB
free storage. Do not build on, partition, or install onto the user's physical
laptop.

Install the build tools:

```bash
sudo apt update
sudo apt install live-build debootstrap squashfs-tools xorriso
```

The repository keeps the Live-build entry point at `config/auto/config`.
Always invoke it explicitly:

```bash
sudo lb clean --purge
sudo rm -f config/all config/common config/bootstrap config/chroot config/binary config/source
sudo sh config/auto/config
sudo lb config --dump
sudo lb build
```

Do **not** use bare `sudo lb config` for this repository. It can fall back to
Live-build's default distribution instead of applying Zenova's Trixie options.
Inspect the effective configuration with `lb config --dump`.

## Failure diagnostics

The GitHub ISO job preserves `live-build.log` on success and failure. If
`lb build` fails, it also prints the first 60 matching error/postinst/
permission-denied lines, saves them to `first-failure.txt`, and captures the
last 200 lines of `chroot/var/log/dpkg.log` (plus the APT terminal log when
available). These files are uploaded as an artifact even when the build fails.
Use the earliest package-maintainer-script error as the starting point; later
`dpkg: too many errors` entries are usually consequences, not root causes.

## Current chroot configuration audit

The only file under `config/hooks/` is
`config/hooks/normal/010-enable-gdm.hook.chroot`. It is a normal-phase hook
that configures GNOME and enables services after package installation; it
does not run before the initial package configuration. The tracked
`config/includes.chroot/` files are static configuration/application files.
The current tree contains no include that replaces `/dev/null`, `/dev/pts`,
`dpkg`, `sudo`, D-Bus, CA certificate stores, or AppArmor maintainer
scripts. No package was removed or weakened to work around the runner failure.

## First ISO milestone

1. Verify the ISO file and SHA-256 checksum.
2. Boot the exact artifact in QEMU with UEFI/OVMF.
3. Confirm the live desktop starts and the installer opens.
4. Inspect the guided free-space screen without committing a disk write.
5. Run the disposable-disk acceptance suite only after the basic boot works.

Do not install this pre-alpha image on a physical disk. QEMU acceptance is
required before physical-hardware testing.

## Scope freeze

Until the first ISO has built and booted in QEMU, work is limited to fixing
build blockers, correcting CI, and keeping documentation accurate. Do not add
features or begin updater/desktop expansion.

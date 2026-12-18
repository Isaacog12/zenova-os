# Building Zenova development images

The active development branch is `test-2-copy`. Keep work off `main` and
the original `test-2` branch. The current target is Debian 13 (Trixie),
amd64, with GNOME Shell + Mutter.

## First milestone: produce an ISO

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
The generated options are split across Live-build's stage-specific
configuration files; do not assume `LB_DISTRIBUTION` must be in
`config/common`. Inspect the effective configuration with `lb config --dump`.

## CI evidence and current failure

On commit `dabc781534cef4ef1944a98092241cb3bdc12253`, GitLab pipeline
`3220316226` passed `lint-and-validate` but failed `build-iso` before
`lb build`. Live-build itself reported
`P: Updating config tree for a debian/trixie/amd64 system`; the subsequent
check incorrectly searched only `config/common` for
`LB_DISTRIBUTION`. The effective value is stored in Live-build's
stage-specific configuration, so the check must inspect `lb config --dump`
rather than one assumed file.

The pipeline correction is to:
- remove stale generated stage configuration files before configuring;
- invoke `sh config/auto/config`;
- capture `lb config --dump` as an artifact;
- verify Trixie and `non-free-firmware` in that effective report;
- then proceed to `lb build`.

The source-validation job passed 17 security checks, 74 installer checks,
the WhiteSur icon validator and 36 unit tests. These are static/source-level
results, not proof that an ISO boots or that the installer safely writes a disk.

## QEMU gate

Once the first ISO exists:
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

## Failure handoff

For a failed job, retain its complete trace and artifacts. Record the job name,
pipeline URL, branch, commit SHA, and final 200 log lines. Do not infer a
successful build from a passing source-validation stage.

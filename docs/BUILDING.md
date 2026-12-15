# Building Zenova development images

The current target is an experimental Debian 13 live image. It is not a
production installer or stable OS release.

## Recommended build environment
Use a disposable Debian 13/Trixie x86-64 VM with at least 8 GB RAM and 40 GB
free disk. The 4 GB laptop target is for running Zenova, not building the ISO.

Install:
```bash
sudo apt update
sudo apt install live-build debootstrap squashfs-tools xorriso
```

From the repository root:
```bash
sudo lb config
sudo lb build
```

The executable `config/auto/config` file applies the checked-in Trixie
configuration. Live-build includes the base and desktop package lists.

## Pre-build checks
```bash
bash scripts/validate-desktop.sh
bash scripts/validate-security.sh
python3 -m py_compile installer/zenova-installer.py installer/storage.py
python3 -m unittest discover -s tests -v
```

## CI
The GitHub Actions workflow validates the desktop and security configuration,
runs installer unit tests, and builds an amd64 ISO. A completed workflow with
a downloadable artifact is required before claiming a successful build.
If a run fails before any job steps are listed, inspect the red job summary in
the Actions UI: that indicates a runner/startup problem rather than a failure
inside the live-build commands. Preserve the exact runner error when reporting
it; do not infer the cause from an empty log.

## Development live-session login
The development boot parameters set the live username to `zenova`. Debian live-config's standard live password is `live`; this is a temporary, publicly known live-session credential, not an installed-system password. Do not use the live session as a persistent personal installation or store private data in it.

## Safe testing
Boot the ISO in QEMU using disposable virtual disks. Never test experimental
partitioning against a physical laptop disk. Record boot logs, memory use,
device detection, networking, suspend/resume and shutdown behavior.

The current Zenova Installer Preview only discovers disks and displays a
non-destructive plan. It cannot partition, format, encrypt or install a
bootloader. A successful ISO build and QEMU boot are prerequisites for adding
and validating real installation writes.

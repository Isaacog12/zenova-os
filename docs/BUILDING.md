# Building Zenova development images

The current target is an experimental Debian 13 live image. It is not a
production installer or stable OS release.

## Recommended build environment
Use a disposable Debian 13/Trixie x86-64 VM with at least 8 GB RAM and 40 GB
free disk. The 4 GB laptop target is for running Zenova, not building the ISO.

Install:
```bash
sudo apt update
sudo apt install live-build debootstrap squashfs-tools xorriso python3-yaml desktop-file-utils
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

## CI and build controls

The GitHub Actions workflow validates the current `test-2` commit on pushes.
The ISO build is a separate job and must be explicitly requested through the
workflow-dispatch input. The GitLab pipeline validates the same GitHub
`test-2` branch; its ISO job is manual and must not be started until validation
passes and a build is intentionally approved.

A completed validation job proves only that the configured static checks and
unit tests passed. A completed ISO build proves that an image was produced and
checksummed; it does not prove that the image boots or that installation is
safe. Record the exact source commit SHA with every build.

If a run fails before any job steps are listed, inspect the runner/job summary.
That can indicate a runner startup problem rather than a failure inside the
live-build commands. Preserve the exact runner error; do not infer the cause
from an empty log.

## Development live-session login

The development boot parameters set the live username to `zenova`. Debian
live-config's standard live password is `live`; this is a temporary, publicly
known live-session credential, not an installed-system password. Do not use
the live session as a persistent personal installation or store private data in it.

## Safe testing

Boot the ISO in QEMU using disposable virtual disks. Never test experimental
partitioning against a physical laptop disk. Record boot logs, memory use,
device detection, networking, suspend/resume and shutdown behavior.

Calamares is configured as the graphical installer, but its complete install
and dual-boot flows have not yet passed QEMU validation. The separate Zenova
Storage Plan Preview only discovers disks and displays a non-destructive plan;
it cannot partition, format, encrypt or install a bootloader. Do not install
this pre-alpha image on a physical disk until the documented VM tests pass.

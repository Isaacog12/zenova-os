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
GitHub Actions `.github/workflows/ci.yml` is the intended source-validation and
Debian-package workflow. Its first successful run is not yet verified. The
workflow does not currently build an ISO. ISO construction requires a runner
with sufficient free disk space (at least 32 GiB in `/work`) and working
mount/device-node support; do not assume a standard hosted runner satisfies
those requirements.

Before any ISO is released, the build pipeline must run `dpkg --audit` and
`apt-get check`, then run `scripts/validate-live-iso.sh`. That validator checks
the boot catalog, extracts `live/filesystem.squashfs`, runs `unsquashfs -t`
across the complete filesystem, and checks required installer, greeter, welcome
and updater files. A GitHub-compatible release artifact and checksum publishing
route remains to be implemented.

A source-level change or a successful package build is not proof that the
pipeline passed. No successful current-main GitHub Actions run, ISO build, QEMU boot or installer
run is being claimed until the corresponding jobs and runtime tests succeed.

## Development live-session login
The live username is `zenova`. Before greetd starts, a systemd unit generates
a new random YESCRYPT password for each Live boot. The graphical `wlgreet` screen
shows that temporary credential in the branded background; it is not the
installed user's password. After login, Zenova Live Welcome opens with
graphical actions for Install Zenova (Calamares), Explore, Recovery and desktop
personalization.

## Safe testing
Boot the ISO in QEMU using disposable virtual disks. Never test experimental
partitioning against a physical laptop disk. Record boot logs, memory use,
device detection, networking, suspend/resume and shutdown behavior.

Calamares is the configured disk installer and is launched from the Live
Welcome window. The separate GTK storage-plan preview remains read-only. The
Calamares flow has not yet passed QEMU disposable-disk or physical laptop
installation tests; do not install over important data until those release
gates pass.

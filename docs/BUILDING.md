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
sudo bash scripts/build-zenova-iso.sh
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
GitHub Actions `.github/workflows/ci.yml` runs source/package checks on `main`.
The ISO job runs when manually dispatched or when a `v*` tag is pushed. It uses
the checked-in `scripts/build-zenova-iso.sh` entry point and does not require
GitLab variables or a pre-published Zenova APT repository. The ISO job deliberately targets a self-hosted Linux x86-64 runner labelled
`zenova-iso`. GitHub's standard private-repository runners provide only 14 GB
of SSD storage, which is below this project's 32 GiB build-space requirement.
Using a standard runner here would predictably fail; using a larger hosted
runner may incur charges. The self-hosted runner must have at least 8 GB RAM,
40 GB free disk (with 32 GiB available to the build workspace), `sudo` access,
and working private-mount/device-node support. Register it in GitHub under
**Settings → Actions → Runners** and add the custom label `zenova-iso`. The
build script fails early if the host capabilities or free-space requirement
are absent.

The build script runs `dpkg --audit` and `apt-get check` inside the live chroot
before creating the ISO. The validator checks the ISO data area and El Torito
boot catalog, extracts `live/filesystem.squashfs`, runs `unsquashfs -t` across
the complete filesystem, and checks required installer, greeter, welcome and
updater files. It then records a SHA256 checksum. GitHub Actions retains the
ISO and checksum manifest as a workflow artifact.

A source-level change or a successful package build is not proof that the
pipeline passed. The ISO build and integrity gate are now defined in source,
but no successful current-main ISO build is being claimed until the workflow
actually completes.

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

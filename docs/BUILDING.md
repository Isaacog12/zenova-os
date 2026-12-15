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
GitLab `.gitlab-ci.yml` is the active build and release pipeline; GitHub
Actions are not used. Validation and Pages publishing use the small hosted
runner. ISO construction uses the 50 GB `saas-linux-medium-amd64` runner,
requires at least 32 GiB free in `/work`, and checks device/mount capability
before live-build.

After `lb chroot`, CI checks `dpkg --audit` and `apt-get check` before
creating the ISO. After `lb binary`, `scripts/validate-live-iso.sh` checks
the boot catalog, extracts `live/filesystem.squashfs`, runs
`unsquashfs -t` across the complete filesystem, and checks required installer,
greeter, welcome and updater files. The ISO and its SHA256 manifest are
uploaded to the GitLab Generic Package Registry. Verify the downloaded image
with the published `SHA256SUMS` before writing it to USB.

A source-level change or a successful package build is not proof that the
pipeline passed. No successful current-main pipeline, QEMU boot or installer
run is being claimed until the actual GitLab job and runtime tests succeed.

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

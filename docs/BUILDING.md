# Building Zenova development images

The active redesign branch is test-2-copy in the
Isaacog12/zenova-os repository. Do not push this work to main or the original
test-2 branch.

The current image is experimental. It is not a production installer or stable
OS release. The selected desktop architecture is GNOME Shell + Mutter.

## Build environment

Use a disposable Debian 13/Trixie x86-64 VM with at least 8 GB RAM and 40 GB
free disk. Install:

    sudo apt update
    sudo apt install live-build debootstrap squashfs-tools xorriso \
      python3-yaml desktop-file-utils

## Static checks

    bash scripts/validate-desktop.sh
    bash scripts/validate-security.sh
    python3 -m py_compile installer/zenova-installer.py installer/storage.py
    python3 -m unittest discover -s tests -v

These checks validate source/configuration syntax only. They do not prove the
desktop appearance, boot flow, installer safety, Windows preservation or
software update behaviour.

## CI

GitHub Actions and GitLab now target the GitHub test-2-copy branch. The ISO
build remains a separate, manual action. Do not build or install an ISO until
the QEMU visual and disk-safety acceptance suites pass and their screenshots,
logs and exact source SHA are reviewed.

A runner failure before any job steps are listed is an infrastructure/startup
failure, not a passing test and not evidence that source validation ran. Keep
the failed run URL and runner details when reporting it.

## Safe test policy

- Use disposable QEMU disks only; never test experimental partitioning against
  a physical laptop disk.
- The required dual-boot fixture is a 500 GB virtual disk with a 200 GB NTFS
  Windows partition and the remainder unallocated.
- Record pre-install and post-install hashes of the Windows partition.
- Record the EFI System Partition contents before/after and verify it was not
  reformatted.
- Capture each installer step and desktop acceptance surface.
- Do not describe a feature as complete without evidence from the same commit.

## Current installer limitation

Calamares is retained as the installer framework, but its complete install and
dual-boot flows have not passed QEMU validation. The Python storage planner is
read-only; it does not partition, format, encrypt, copy the OS or install GRUB.
Do not install this pre-alpha image on a physical disk.

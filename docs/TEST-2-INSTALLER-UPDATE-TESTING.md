# test-2-copy installer and updater validation

## Scope and safety

This checklist applies only to the `test-2-copy` branch. The installer remains
experimental until the complete VM test matrix below passes. Do not use a
production laptop disk or the user's working Windows installation as a test
target. Use disposable QEMU or VirtualBox virtual disks.

The current configuration uses Calamares with manual partitioning, Debian's
signed GRUB vendor path (`debian`), and does not install over the existing EFI
fallback loader. Windows detection is enabled through os-prober.

## Static validation

Run:

```bash
bash scripts/validate-security.sh
bash scripts/validate-installer.sh
bash scripts/validate-desktop.sh
python3 -m unittest discover -s tests -v
```

## UEFI clean-install test

1. Create a disposable UEFI VM with a blank 40 GiB virtual disk.
2. Boot the Zenova ISO and launch **Install Zenova** from the desktop.
3. Confirm the Calamares branding and slideshow load without errors.
4. Choose manual partitioning. Create an EFI System Partition (FAT32) and an
   ext4 root partition on the disposable disk.
5. Review the summary and formatting list before committing.
6. Complete installation, reboot without the ISO, and confirm Zenova starts.
7. Confirm the installed system has a valid `/etc/fstab`, kernel and initramfs,
   GRUB configuration, and a firmware boot entry.

## Windows dual-boot test

1. Create a separate disposable UEFI VM and install Windows to its virtual disk.
2. Shrink the Windows volume from within Windows, leaving unallocated space.
3. Boot Zenova and use manual partitioning only.
4. Create the Zenova root partition only in the unallocated space.
5. Mount the existing EFI System Partition at `/boot/efi` and leave its format
   option disabled. Do not format Windows or recovery partitions.
6. Complete installation and verify both Windows Boot Manager and Zenova remain
   bootable. Confirm Windows files and recovery partitions remain intact.

## Cancellation and failure tests

1. Cancel before the final installation confirmation and verify no partition
   table changes occurred.
2. Test a missing/invalid EFI partition and confirm Calamares blocks or clearly
   reports the invalid layout rather than silently continuing.
3. Test a VM with EFI variables unavailable and confirm the installer reports
   the bootloader problem clearly. Do not treat copied EFI files alone as proof
   that a firmware boot entry was created.

## Updater tests

1. Open Zenova Update Manager and verify it starts without Python or GTK errors.
2. Check for updates and verify the package plan and versions are displayed.
3. Confirm installation requires administrator authentication.
4. In a disposable installed VM, use a local signed APT test repository with a
   newer test package. Verify only reviewed packages are upgraded.
5. Verify unsigned or invalid repository metadata is rejected.
6. Change the simulated package plan after review; the updater must require a
   fresh review rather than installing the stale plan.
7. Verify transactions that would remove packages are blocked.

## Release gate

Do not distribute an ISO as a production installer until the static checks,
clean-install VM, Windows dual-boot VM, cancellation tests, updater tests, live
media integrity checks, and a complete ISO build all pass. Record the exact
source commit and test logs alongside the ISO. A successful static validation
is not a substitute for installation testing.

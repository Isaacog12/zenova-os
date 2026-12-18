# test-2-copy installer and updater validation

## Scope and safety

This checklist applies only to `test-2-copy`. Never run installer or disk-write
tests on the user's HP laptop or any physical disk. Use disposable QEMU VMs.

The current design uses Calamares manual partitioning. The installer must not
automatically shrink, format, or replace an existing Windows partition.

## Static validation

Run:

```bash
bash scripts/validate-security.sh
bash scripts/validate-installer.sh
bash scripts/validate-desktop.sh
python3 -m unittest discover -s tests -v
```

## Boot-straight-to-setup test

1. Build the ISO only after the fast source validation passes.
2. Boot it in QEMU once with BIOS/Syslinux and once with UEFI/OVMF.
3. Confirm the default live entry starts automatically without a visible menu.
4. Confirm holding Shift or pressing Esc during the boot window exposes the
   fallback menu.
5. Confirm the live user `zenova` logs into GNOME automatically.
6. Confirm Calamares launches automatically and is authorized only for that
   live user.
7. Cancel the installer and reboot the VM. Confirm the live session starts
   normally again.

## Free-space dual-boot acceptance test

Create a disposable 500 GB QEMU disk. Install Windows into a 200 GB NTFS
partition, leave the remaining space unallocated, and create a Windows EFI
System Partition. Snapshot the VM before testing.

Before installing Zenova:

- Record the Windows NTFS partition start, size, and SHA-256 checksum.
- Record the files and checksums under `EFI/Microsoft`.
- Record the existing EFI fallback file, if present.
- Record `efibootmgr -v` output.

In Calamares:

1. Choose manual partitioning. Do not choose Erase or Alongside.
2. Select only the unallocated/free-space region and create Zenova's root
   partition there.
3. Select the existing FAT32 EFI System Partition and set its mount point to
   `/boot/efi`.
4. Leave the EFI partition's Format option unchecked.
5. Do not select, resize, format, or delete any Windows NTFS, MSR, or Recovery
   partition.
6. Review the final operation summary. Cancel if any Windows partition or the
   existing EFI partition is scheduled for formatting.

After installation:

- Verify `/etc/fstab` contains the root and EFI mounts, with the EFI mount at
  `/boot/efi`.
- Verify `findmnt /boot/efi` identifies the existing ESP.
- Verify the Windows NTFS partition's start, size, and SHA-256 checksum are
  unchanged.
- Verify every file under `EFI/Microsoft` has the same checksum as before.
- Verify the existing fallback EFI file is unchanged.
- Verify `efibootmgr -v` contains a separate **Zenova** entry pointing to
  `\\EFI\\debian\\shimx64.efi`, while Windows Boot Manager remains.
- Verify the signed Debian GRUB files exist under `EFI/debian`. This vendor
  directory is required by Debian's signed GRUB binary; it is separate from
  `EFI/Microsoft`.
- Boot both Zenova and Windows independently.

The installer must not use `EFI/BOOT/BOOTX64.EFI` as an installation target.
The fallback path is left untouched.

## Cancellation and failure tests

1. Cancel before final confirmation and verify no partition-table changes.
2. Test a missing or invalid ESP; the installer must stop with a clear error.
3. Test UEFI firmware variables unavailable; the installer must report that it
   cannot register a firmware boot entry.
4. Test a disk without enough free space; the installer must not select or
   resize Windows partitions automatically.

## Updater tests

1. Open Zenova Update Manager and verify it starts without Python or GTK errors.
2. Check for updates and verify the package plan and versions are displayed.
3. Confirm installation requires administrator authentication.
4. In a disposable installed VM, use a local signed APT test repository with a
   newer test package. Verify only reviewed packages are upgraded.
5. Verify unsigned or invalid repository metadata is rejected.
6. Change the simulated package plan after review; require a fresh review.
7. Verify transactions that would remove packages are blocked.

## Release gate

Do not distribute an ISO as a production installer until source validation,
BIOS/UEFI boot, clean install, free-space dual boot, Windows partition checksum,
EFI preservation, cancellation, updater, live-media integrity, and screenshot
acceptance tests all pass. Record the exact source commit and logs alongside
the ISO. Static checks are not a substitute for VM installation tests.

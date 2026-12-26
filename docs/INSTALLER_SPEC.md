# Installer Specification — Guided Free-Space First

## Current branch implementation

The live-session installer is Zenova Setup, a Windows-style wizard. It lists every drive with its partitions and unallocated space, including partitions with no free space left. A partition can be chosen when it is at least 20 GB, is not the EFI/reserved/swap partition, is not on the USB Zenova started from, and the computer has an EFI partition to hold the boot files. Choosing a partition formats it as ext4 after an explicit confirmation; choosing unallocated space creates a new partition there. The account page asks only for a username and a password.

**Evidence:** the guided picker, storage helper, Calamares custom job and
configuration are **IN SOURCE**. GitLab CI reported 74 static installer
checks and 36 unit tests passing on commit
`dabc781534cef4ef1944a98092241cb3bdc12253` (**PROVEN BY CI**, static/unit
scope only). No ISO has yet booted in QEMU, so no disk-write or install flow
is runtime-proven.

## Required safety invariants

1. Enumerate disks using stable identifiers (model, serial, size and WWN where available).
2. Show existing partitions and free extents without modifying them.
3. Permit automatic guided installation only on supported GPT/UEFI disks with one readable FAT EFI System Partition and no mounted partitions.
4. Require a selected unallocated extent of at least 20 GiB.
5. Display a human-readable confirmation naming the target disk, selected free-space capacity, new ext4 root partition and preserved EFI partition.
6. Revalidate disk identity, partition table, every existing partition's geometry and identifiers, the free extent and EFI free capacity immediately before writing.
7. Create only one new partition wholly inside the selected free extent.
8. Format only the new root partition; never format, resize, delete or move existing partitions or the EFI System Partition.
9. Revalidate the resulting partition and filesystem before passing the plan to Calamares.
10. Keep the manual partition editor in the separate Advanced configuration.
11. Record structured diagnostics and stop safely if any precondition changes.

## Explicit non-goals of the guided path

- It does not automatically shrink Windows or other existing partitions.
- It does not choose a disk or free extent on the user's behalf.
- It does not format the existing EFI System Partition.
- It does not claim that a placeholder NTFS/EFI QEMU fixture is a bootable Windows installation.
- It does not enable LUKS2 or Btrfs installation until those workflows have separate tested implementations.

## Runtime acceptance gate

Use disposable QEMU disks only. Before any physical-hardware test, prove:
- live ISO boot under UEFI/OVMF;
- disk picker visibility and correct free-space selection;
- cancellation without partition-table changes;
- successful install into the selected free extent;
- existing EFI and NTFS partition byte preservation;
- separate Zenova firmware entry and installed-system boot;
- successful boot of the installed disk after removing the ISO.

Static checks and unit tests do not replace this gate.

# Zenova guided free-space installer

## Normal installation path

The live-session launcher starts `zenova-disk-picker`, not the Calamares partition editor.

1. The picker lists disks and draws a horizontal partition bar for each disk.
2. Existing partitions are shown as read-only segments. Unallocated extents are selectable **Free space** segments.
3. Automatic installation is enabled only for GPT disks with an existing FAT EFI System Partition and no mounted partitions.
4. Selecting a free-space extent shows a plain-English confirmation. It names the disk and selected capacity, states that a new ext4 root partition will be created there, and states that the existing EFI partition will only be mounted at `/boot/efi` and will not be formatted, resized or replaced.
5. The Polkit-authorized helper re-discovers the disk and revalidates its identity, partition table, free extent, EFI UUID and every existing partition's geometry, filesystem UUID and PARTUUID.
6. It creates one new GPT Linux partition wholly inside that selected free extent. It then compares the existing partition records again. Formatting is permitted only after the old records are unchanged and the new partition exactly matches the selected sector range.
7. Before creating any partition, the helper mounts the existing EFI System Partition read-only and checks available space. It aborts with a plain message if fewer than 32 MiB are free. The same capacity check is repeated before the bootloader copies any signed EFI files. Only the newly created root partition is formatted as ext4. The helper checks the existing partition records and EFI filesystem identity again, then writes a root-owned plan under `/run/zenova/partition-plan.json`.
8. Calamares' `zenova-partition` Python job revalidates that plan and supplies the root and existing EFI partition to Calamares global storage. Calamares' normal mount, unpackfs, fstab and bootloader jobs then perform the installation.

The EFI partition is not selectable in the normal flow. There is no EFI Format checkbox in the normal flow.

## Secure Boot GRUB configuration lookup

The Debian Trixie GRUB 2.12 source package includes the `network/add fw_path variable to detect config file on efi` patch. It sets the EFI image's directory as `fw_path`, and GRUB checks for `grub.cfg` beside the loaded EFI image before falling back to the compiled prefix. Therefore, when `grubx64.efi` is loaded from `EFI/Zenova`, its first configuration lookup is `EFI/Zenova/grub.cfg`; `/EFI/debian` is only the fallback prefix. The installer sets `efiBootloaderId: Zenova` and the GRUB wrapper refuses to report success unless `EFI/Zenova/grub.cfg` exists beside the signed image and the new firmware entry is labelled **Zenova**.

## Hard safety boundaries

The automatic helper refuses to proceed when:

- The selected disk is no longer present or its stable identity changed.
- The disk is not GPT, is read-only, or has mounted partitions.
- There is no existing FAT EFI System Partition with readable UUIDs.
- The selected free-space extent no longer exists or is smaller than 20 GiB.
- The selected sector range overlaps any existing partition.
- Any existing partition's path, start, size, PARTUUID, partition type, filesystem type, filesystem UUID or mountpoints differ from the pre-write snapshot.
- The new partition is not exactly the selected sector range.
- The existing EFI System Partition has less than 32 MiB free, or its available space cannot be measured safely. This check happens before the first partition-table write.
- The new root filesystem or existing EFI filesystem fails verification.

The only partition-table write in the guided path is `parted mkpart` for the new partition. The only filesystem-formatting command is `mkfs.ext4` against that newly discovered partition device. There is no command to format, delete, move or resize an existing partition, and no command to format the EFI partition.

If a post-partition-table check fails, the installer stops before formatting and reports a safety error. It does not try to repair or rewrite existing partitions.

## Advanced path

The **Advanced partitioning** button launches Calamares with `/etc/calamares-advanced/settings.conf`. That separate configuration exposes the standard Calamares partition editor. It is intentionally not part of the normal guided path.

## Development and acceptance

Fast CI runs syntax checks, static installer validation and unit tests for stale free extents, overlapping extents, partition-metadata changes and formatting-target selection.

The required runtime acceptance remains a disposable QEMU VM, never a developer's physical laptop:

- 500 GB GPT disk.
- Existing EFI System Partition.
- 200 GB NTFS Windows partition and the remaining unallocated space.
- Remaining unallocated space.
- Capture the Windows partition and EFI file checksums before installation.
- Install Zenova by selecting only the displayed Free space segment.
- Verify the new root partition occupies only that free extent.
- Verify the existing EFI partition is mounted at `/boot/efi`, remains unformatted, and receives a separate UEFI firmware entry labelled **Zenova**, while Debian's signed GRUB image and its initial `grub.cfg` are kept together under `EFI/Zenova`; current GRUB checks the image directory (`$fw_path`) before falling back to its compiled `/EFI/debian` prefix.
- Verify the Windows partition and `EFI/Microsoft` files are byte-for-byte unchanged.
- Verify the Windows boot files remain byte-for-byte unchanged. The QEMU fixture does not contain a bootable Windows installation, so it does not claim to test Windows booting.

The QEMU fixture uses deterministic placeholder files under `EFI/Microsoft` and the other ESP directories; it is a byte-preservation test, not a bootable Windows installation. The NTFS partition is formatted as NTFS and hashed as a raw partition device.

The QEMU workflow first builds and audits the production ISO. It then creates a separate acceptance-only ISO overlay containing an unattended Calamares runner, temporary test user and serial verification setup; the production ISO is checked to ensure none of these files are present. The acceptance VM uses a 500 GB disk with a 100 MiB ESP, 200 GB NTFS partition and remaining unallocated space. It runs the unattended Calamares install sequence (partition preparation, mount, filesystem unpack, machine ID, fstab, initramfs, bootloader, cleanup and unmount) into that free space, powers off, boots the installed disk (without the ISO) with OVMF Secure Boot enabled and disabled, verifies the Zenova NVRAM entry, /boot/efi fstab mount and EFI/Zenova files, and rechecks the NTFS partition and every pre-existing ESP file after installation and after the installed OS boot. Failures retain the VM screenshot, QEMU serial capture and logs as workflow artifacts. The test user and serial-getty setup exist only in the disposable VM.

A passing unit test or static validator is not a substitute for this QEMU acceptance run.

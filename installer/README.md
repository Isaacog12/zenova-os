# Zenova installer — test-2-copy

## Normal guided free-space path

The live GNOME session launches the Zenova disk picker, not the Calamares
manual partition editor.

1. The picker lists disks and their existing partitions as read-only segments.
   Unallocated extents are selectable **Free space** areas.
2. Automatic guided installation is limited to GPT disks with exactly one
   readable FAT EFI System Partition and no mounted partitions.
3. Select a free extent of at least 20 GiB. The picker explains the target disk,
   capacity, new ext4 root partition and preservation of the existing EFI
   partition before asking for explicit confirmation.
4. The privileged helper re-discovers and revalidates the disk identity,
   partition table, selected free extent, existing partition metadata and EFI
   free capacity.
5. It creates one new partition wholly inside the selected unallocated extent
   and formats only that new partition as ext4. Existing partitions and the
   EFI filesystem must remain unchanged.
6. The helper writes a root-owned installation plan. The custom Calamares
   `zenova-partition` job validates the plan and supplies the root and existing
   EFI partition to Calamares for mount, OS deployment, fstab and bootloader
   configuration.

The guided path does **not** shrink Windows partitions or format the EFI
System Partition.

## Advanced partitioning

The **Advanced partitioning** button launches a separate Calamares
configuration which exposes the normal manual partition editor. Use it only
when you understand and have reviewed every operation Calamares proposes.
Do not use Alongside, Replace or Erase for the first test.

## Evidence and safety restrictions

The picker, partition-writing helper, custom Calamares module and source
validators are present in the branch. Static validation and unit tests have
passed on an earlier commit, but no built ISO has yet completed QEMU boot and
installation acceptance. A unit test is not proof of real partition-table,
filesystem or firmware behaviour.

Use disposable QEMU disks only. Do not run the guided helper or Calamares
against a physical disk until the ISO has booted and the complete QEMU
installation/preservation matrix passes.

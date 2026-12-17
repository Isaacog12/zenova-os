# Zenova installer (test-2)

The live image now includes **Calamares**, a graphical disk installer. The previous
read-only Python storage planner remains available for diagnostics, but it is not
the installation engine.

## Intended installation workflow

1. Boot the Zenova live ISO in UEFI mode and open **Install Zenova**.
2. Select the installation language and keyboard layout.
3. Choose manual partitioning.
4. Select an existing free/unallocated region or a dedicated target disk.
5. Create/select a Linux root partition (ext4 is the default supported choice).
6. On a UEFI machine, select the existing EFI System Partition and mount it at
   `/boot/efi`. **Do not format the Windows EFI partition** when dual-booting.
7. Review the summary carefully, especially every partition marked for formatting.
8. Confirm installation only after checking the target disk and partition list.

## Dual boot with Windows

For the first test, shrink the Windows partition using Windows Disk Management
before booting Zenova. Leave the resulting space unallocated. In Calamares, create
the Zenova root partition in that free space and reuse the existing EFI System
Partition without formatting it. Keep Windows partitions and recovery partitions
unselected.

Do not use Calamares' automatic **Alongside**, **Replace** or **Erase** choices
in this test build; those paths have not been validated and may resize or overwrite
partitions. Use **Manual partitioning** only after shrinking Windows from Windows
Disk Management and confirming the resulting unallocated space. Back up important
files before any OS installation. Never choose erase-disk when Windows or other
data must be preserved.

## Test status and restrictions

Calamares configuration and packages are now included, but the installer has not
yet passed a full QEMU installation test. Treat this as an experimental installer.
Do not use it on a physical disk until the QEMU tests in
`docs/TEST-2-INSTALLER-UPDATE-TESTING.md` pass. The Python storage planner still
reports preview-only and never writes to disks.

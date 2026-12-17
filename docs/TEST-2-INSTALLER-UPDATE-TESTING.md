# test-2 installer and updater validation

## Safety boundary

Run every test in QEMU/VirtualBox with disposable virtual disks. Do not connect a
physical laptop disk, USB backup disk, or production Windows disk to the VM. The
current installer is experimental and has not yet been qualified for physical use.

## Installer tests

1. Create a UEFI VM with a blank 40 GiB virtual disk. Boot the Zenova ISO and
   confirm **Install Zenova** launches Calamares.
2. Select **Manual partitioning** only. Do not use automatic Alongside, Replace
   or Erase modes until those paths are separately validated. Create an EFI System
   Partition and an ext4 root partition on the blank virtual disk. Review the
   format list before committing.
3. Complete installation, reboot without the ISO, and verify Zenova boots from
   the virtual disk.
4. Create a separate UEFI test VM with Windows installed on a disposable virtual
   disk. Shrink its NTFS partition inside Windows and leave unallocated space.
5. Boot Zenova, use **Manual partitioning**, and select only that unallocated
   space for the Linux root partition,
   mount the existing EFI System Partition at `/boot/efi`, and leave its format
   checkbox disabled. Do not select Windows or recovery partitions for formatting.
6. Complete installation and verify both Windows Boot Manager and Zenova appear
   in the firmware/GRUB boot flow and both operating systems boot.
7. Repeat a negative test: cancel before the final confirmation and verify the
   virtual disk partition table remains unchanged.

## Updater tests

1. Boot the ISO and confirm **Zenova Update Manager** appears in the applications
   menu and opens without a Python/GTK error.
2. Confirm **Check for updates** triggers administrator authentication, refreshes
   configured APT metadata, and displays a package plan.
3. With no updates available, verify the Install button remains disabled.
4. In a disposable installed VM, configure a local signed APT test repository
   with a newer test package. Confirm the updater displays the package and version.
5. Click Install, approve the administrator prompt, and verify only reviewed
   packages are upgraded. Confirm APT refuses invalid or unsigned repository
   metadata.
6. Change the simulated package plan between review and install; the updater
   must force a fresh review instead of installing the stale plan.
7. Confirm a transaction that would remove packages is blocked by
   `--no-remove`.

## Release gate

Do not distribute this ISO as an installable release until all installer tests,
updater tests, live-media integrity checks, and a complete ISO build pass. Record
the exact source commit SHA and test logs with the resulting ISO.

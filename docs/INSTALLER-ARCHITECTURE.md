# Zenova Installation and Live USB Architecture

## Installer direction

Zenova uses Debian 13 (Trixie)'s Calamares 3.3.14 package as the disk-installation engine rather than implementing partition-table, filesystem and bootloader writes in a new GTK program. Calamares is distribution-independent and provides automated alongside/replace/erase and manual partitioning; Zenova supplies its own branding, module configuration and live-image integration.

## Guided flow

1. Welcome and installer requirements.
2. Locale and time-zone selection.
3. Keyboard selection.
4. Storage selection and partitioning (alongside, replace, erase or manual where supported by Calamares).
5. User account and password setup.
6. Summary of planned changes.
7. Explicit pre-install confirmation.
8. Installation progress while the live SquashFS is copied, target system configured and bootloader installed.
9. Completion screen; the user can choose to reboot.

## Storage and data safety

- The partitioning page starts with no preselected action; users must deliberately choose an installation mode.
- The installer shows its planned partition operations before execution and asks for a final confirmation.
- The existing EFI System Partition is mounted at `/boot/efi`; the configuration does not create a replacement ESP for alongside/manual installs.
- Alongside mode delegates supported partition shrinking and free-space installation to Calamares/KPMCore. Existing Windows or data partitions should not be selected for formatting.
- Manual partitioning is for users who understand mount points and formatting. The root filesystem must be assigned to `/`; an existing EFI partition should be mounted at `/boot/efi` without formatting it.
- Automated LUKS options are disabled until Zenova has a fully tested encrypted boot and recovery path.
- GRUB is configured for UEFI and legacy BIOS. Debian's GRUB EFI package uses the `debian` EFI directory name; Zenova branding remains in the installer UI and boot menu. The installer does not overwrite the generic EFI fallback boot path.
- GRUB's OS-prober is enabled to discover other operating systems where supported.
- A separate read-only Zenova storage preview remains available and never writes to disks.

## Important pre-install checks

- Back up important files before changing partitions. No installer can guarantee preservation if the disk, filesystem, firmware or power fails.
- On Windows dual-boot systems, disable Windows Fast Startup/hibernation and suspend BitLocker/device encryption before resizing. Keep the BitLocker recovery key available.
- Do not install while the target disk or its partitions are mounted/in use. Disconnect backup drives and other disks that are not part of the installation.
- Secure Boot signing/enrollment is not yet qualified; the initial GRUB configuration is not advertised as Secure-Boot-ready.
- The initial installer profile is amd64. Other architectures are not in this ISO's support scope yet.

## Graphical Live USB entry

The boot-to-session path uses greetd with the Wayland wlgreet greeter hosted by labwc. The Trixie gtkgreet 0.8-1 package was rejected after Debian bug #1120433 reported unauthenticated arbitrary command execution in its greeter command selector; Zenova instead uses wlgreet with a fixed `labwc` session command. The Debian wlgreet package depends on Sway, but Zenova continues to use labwc as its actual desktop compositor. In Live Mode, a per-boot random password is shown on the greeter artwork and is regenerated for each boot. After authentication, the desktop autostart opens the Zenova Live Welcome window. Its actions open Calamares, continue into the live desktop, open Recovery Center, or personalize the live desktop. The Live Welcome is not the disk installer itself; Calamares performs the actual disk installation.

The graphical greeter and welcome flow are source-configured but still require QEMU and physical USB boot tests before release qualification.

## Live USB

The live session also includes a Zenova Recovery Center for a limited, safe rescue workflow: it excludes the running live medium, inventories data partitions, and offers read-only mounts for supported ext, XFS, Btrfs, NTFS, FAT and exFAT filesystems. It never formats, repairs or writes to a partition. Encrypted volumes, filesystem repair, Windows BitLocker recovery and bootloader repair are not implemented in this tool.



The live-build ISO remains a hybrid image and includes `live-boot`/`live-config`. Calamares reads `/run/live/medium/live/filesystem.squashfs` as its installation source. The USB containing the running live environment must never be selected as the installation target.

## Qualification status

- Source configuration and package integration are committed on GitHub main; runtime qualification remains pending.
- Automated YAML and package-profile tests are added; they still need a successful CI run.
- No current ISO has been built with this installer configuration and boot-tested.
- No QEMU disposable-disk installation has been completed.
- No physical dual-boot, Windows preservation, reboot, recovery or hardware test has passed.
- The older GTK storage-plan preview remains non-destructive; Calamares is the new installation engine, but it must not be treated as production-ready until its end-to-end install tests pass.


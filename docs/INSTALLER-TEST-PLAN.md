# Zenova Installer and Live USB Test Plan

## Gate 1 — Build and configuration validation

- Confirm Debian Trixie resolves every package in the live package profiles.
- Parse every Calamares YAML file and test the expected show/exec sequence.
- Verify every configured Calamares module exists in the built image.
- Verify the live SquashFS path exists in the ISO.
- Run `scripts/validate-live-iso.sh` against the final ISO; it must verify the boot catalog, extract the actual `live/filesystem.squashfs`, pass `unsquashfs -t` over every block, and confirm the installer, graphical greeter, Live Welcome and update bootstrap are present.
- Verify the Zenova installer desktop entry, branding stylesheet, GRUB configuration and read-only recovery app are present.
- Run Python unit tests and shell validators.

## Gate 2 — Live USB boot in QEMU

Boot the ISO in both UEFI and legacy BIOS virtual machines. Confirm the graphical gtkgreet screen appears (not a text login), the temporary live password is visible, and authentication starts labwc. Confirm the Live Welcome window opens automatically and its Install Zenova action starts Calamares, while Explore and Recovery open their intended screens. Confirm Waybar, dock, network controls and file manager start. Check display scaling, keyboard input, lock, logout, shutdown, reboot and suspend.

## Gate 3 — Disposable-disk installation

Use newly created virtual disks only; never use a developer's real laptop disk.

1. UEFI install to an empty GPT disk; verify EFI System Partition, root filesystem, GRUB entry and successful reboot.
2. BIOS install to an empty MBR disk; verify BIOS GRUB installation and reboot.
3. Manual partitioning; verify root and EFI filesystem restrictions and the final action summary.
4. Alongside test using a disposable Windows VM; verify NTFS resize, existing EFI reuse, Windows boot entry and both operating systems boot.
5. Create an untouched data partition with known files and checksums; verify it remains unchanged after alongside and manual installs when not selected for formatting.
6. Cancel before the final confirmation and verify no partition operations are applied.
7. Exercise install failure handling and collect Calamares logs.

## Gate 4 — Recovery checks

- Confirm the live USB is excluded from recovery choices.
- Confirm supported filesystems mount read-only with filesystem-specific no-replay/no-recovery options.
- Verify data can be copied to a separate backup disk.
- Verify encrypted partitions are clearly unsupported rather than mounted.
- Verify unmount and refresh actions.

## Gate 5 — Physical laptop acceptance

Only after all disposable-disk tests pass, use spare hardware and a backed-up USB workflow. Test Wi-Fi, Bluetooth, audio, graphics, touchpad, brightness, suspend/resume, UEFI boot, Windows dual boot, and recovery. Keep Secure Boot and encrypted-install testing as separate release gates until signing and unlock flows are qualified.

## Safety rule

Never use an important personal disk as a test target. A development installer ISO must not be advertised as production-ready until the full test matrix passes.

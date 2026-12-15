# Zenova Security Incident and Recovery Procedures

These procedures are conservative first-response guidance. Do not attempt destructive repair on a disk containing the only copy of important data. Use trusted recovery media and preserve evidence when compromise is suspected.

## Suspected malware or account compromise

1. Disconnect Wi-Fi and Ethernet. Do not reconnect the device to a trusted network.
2. Stop entering passwords, payment details or other secrets on the suspected system.
3. If practical, photograph the displayed error or alert and record the approximate time. Do not delete logs or suspicious files.
4. From a separate, known-clean device, change passwords for accounts used on the affected computer. Revoke active sessions and tokens where the service supports it.
5. Boot trusted, verified recovery media. Do not run unknown cleanup scripts or downloaded "repair" tools as root.
6. Copy personal documents only after careful inspection. Do not restore executables, scripts, browser extensions or unknown archives blindly.
7. If system integrity cannot be established, back up verified personal data and reinstall from a verified Zenova image. Re-enable encryption and restore only reviewed data.
8. Report the issue through the published Zenova security contact once that contact is established.

## Lost or stolen device

- Treat an unlocked or unencrypted device as potentially exposed.
- Revoke sessions and rotate credentials from another clean device.
- If full-disk encryption was enabled, do not share the recovery key. Report the loss to relevant service providers if sensitive accounts or work data were present.
- A second operating system on a dual-boot computer may read unencrypted partitions. Encrypt Zenova's own data partition and avoid sharing sensitive data on unencrypted volumes.

## Failed update

1. Keep the device connected to power. Do not repeatedly force shutdown while package configuration is running.
2. Capture the updater message and note the last package operation.
3. If the desktop still starts, run the updater's check again and review the package state before retrying.
4. If the system cannot boot, start trusted live recovery media and mount the installed system read-only first.
5. Copy important data before attempting package or bootloader repair.
6. Do not claim rollback is available: Zenova's current APT updater does not yet provide atomic system rollback.

## Bootloader or startup failure

1. Confirm the firmware boot order and whether the disk is detected.
2. Boot trusted recovery media in the same firmware mode (UEFI or legacy) as the installation.
3. Identify partitions carefully with the lsblk -f command; do not guess device names.
4. Mount the installed root read-only and back up user data before any repair.
5. Do not run grub-install, filesystem repair or partition changes until the exact disk, EFI partition and installation layout are confirmed.
6. Secure Boot recovery and signed boot-chain repair are not yet qualified for Zenova. Use a known-good firmware boot entry or professional recovery rather than disabling security controls blindly.

## Suspicious USB device

- Do not open or execute files automatically.
- Do not trust unknown USB network adapters or HID devices.
- Disconnect the device if it behaves unexpectedly.
- USBGuard enforcement is intentionally disabled until Zenova has a tested allow-list and a recovery path for keyboards, mice, storage and network devices.

## Evidence and logs

- Preserve /var/log/audit/audit.log, relevant system journal entries and timestamps when safe to do so.
- Local root-owned audit logs can still be altered by a compromised root account; they are not tamper-proof.
- Do not upload logs publicly without reviewing them for usernames, hostnames, network addresses, tokens and other private information.

## Recovery limitations

Zenova's current recovery tools are read-only. LUKS recovery, signed Secure Boot repair, atomic update rollback and a fully tested reinstall-preserving-data workflow remain release blockers. This document is guidance, not proof that a recovery procedure has passed a drill.

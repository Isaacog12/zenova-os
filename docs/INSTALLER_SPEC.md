# Installer Specification — Dual Boot First

The installer must support:
- Install alongside an existing operating system when safe resizing is possible.
- Install into unallocated space.
- Manual partition selection.
- Full-disk installation only after explicit destructive confirmation.
- UEFI/GPT installation and safe EFI System Partition handling.
- Optional LUKS2 encryption.
- Btrfs and ext4.
- Bootloader detection and recovery.
- A clear summary of every disk operation.

## Required safety flow
1. Enumerate disks using stable identifiers (model, serial, size and WWN where available).
2. Detect existing operating systems and mounted partitions.
3. Ask the user to select the target and installation mode.
4. Calculate proposed changes without modifying anything.
5. Display a human-readable before/after partition plan.
6. Require a separate confirmation for formatting, resizing or deleting each affected partition.
7. Revalidate disk state immediately before applying changes.
8. Execute with progress reporting and structured logs.
9. Verify bootloader and installed system.
10. Offer recovery instructions.

Never infer consent from a default button, a previous installation or a generic Continue action.

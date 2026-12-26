# Zenova Setup (installer)

Replaces Calamares. Windows-style flow:

1. **Install now**
2. **Where do you want to install Zenova?** — every drive, every partition (name, total size, free space, type), plus unallocated space. Full partitions are listed and selectable.
3. **Create your account** — username and password only.
4. **Ready to install** — states what will be formatted; tick the box to continue.
5. **Installing** (progress) → **Restart**.

## What it will and won't do
- Formats only the partition you choose (ext4, label Zenova) and marks that one entry as a Linux partition.
- Never formats the EFI partition; adds only `EFI/Zenova`; never writes `EFI/BOOT/BOOTX64.EFI`.
- Refuses: the USB it booted from, EFI/reserved/swap partitions, partitions under 20 GB, mounted partitions.
- After installing it checks that all other partition entries and all pre-existing EFI files are unchanged; otherwise it reports failure.
- If it fails it restores the UEFI boot order and removes only what it added. A partition that was already formatted stays formatted.
- Not implemented: resizing Windows, language/keyboard/time-zone pages (en_US, set the time zone on first start), disk encryption, BIOS install on GPT disks.

## Layout
`wizard.py` (GTK4, user) · `engine.py` (root, via `sudo -n`) · `logic.py` (shared, tested)

## Testing (no disk is touched)
`python3 -m unittest tests.test_zenova_installer` and `bash scripts/validate-installer.sh`.
The real test is a QEMU run on a virtual disk with a Windows-like layout; the old QEMU acceptance fixtures in `tests/qemu-acceptance/` still drive Calamares and must be ported before they can run.

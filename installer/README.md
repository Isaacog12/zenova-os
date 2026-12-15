# Zenova installer

The installer is being developed in safety-first layers.

## Current capability

- Read-only disk discovery through `lsblk`.
- Stable disk identity display.
- Non-destructive installation-plan preview.
- Refusal for read-only, undersized or mounted target disks.
- Explicit acknowledgement for an erase-mode preview.

## Deliberate limitation

**Disk modification is not implemented.** There is no partitioning, formatting,
filesystem creation, encryption, bootloader installation or copy-to-disk operation
in this version. The plan always reports `execution_status: NOT_IMPLEMENTED`
and contains an empty operation list. This is intentional: the installer must
not risk user data until its transaction executor and VM test suite are complete.

Run discovery:
```bash
python3 installer/zenova-installer.py --list-disks
```

Preview an alongside plan:
```bash
python3 installer/zenova-installer.py --plan /dev/sda --mode alongside
```

The target path is only an example. Select a disk only after verifying its model,
size and stable identity. Never run experimental disk tooling against a real
installation.

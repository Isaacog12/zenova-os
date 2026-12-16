# Zenova engineering decisions

## 2026-12-16

1. GitHub `Isaacog12/zenova-os` `main` is the canonical source branch. Starting revision before this checklist commit: `ad28fba04930775afb2b223cb8cc8234ff267e42`.
2. No checklist item is complete based on source presence alone. Existing test definitions, CI YAML, scripts and documentation are not runtime evidence.
3. No real disks will be touched. Installer, partition-table, EFI and bootloader tests must use disposable QEMU virtual disks and OVMF/SeaBIOS.
4. Do not offer an ISO for download or flashing until the exact candidate passes SHA256 verification, xorriso media verification, strict SquashFS validation and automated VM boot checks.
5. Preserve existing EFI boot paths. Do not enable a generic EFI fallback overwrite unless a VM test proves the prior EFI path remains intact on failure.
6. Physical laptop, battery, suspend/resume, touchpad, brightness-key and wireless qualification must be BLOCKED-HUMAN, never simulated or inferred.
7. Build prerequisites and public APT trust configuration must be documented without embedding private signing material.
8. Work against `main` as requested. For a GitLab failure, use a focused branch from the failing tested commit and merge the verified fix into `main`.
9. Checklist items are ticked only after repeatable evidence is committed under `/evidence/`. Logs must not contain credentials, private keys or personal data.

# Zenova Security Baseline

## Threat model
Protect users against malicious applications, untrusted downloads, network attacks, privilege escalation, tampered updates and accidental data loss. Physical access and firmware compromise require additional protections and cannot be fully solved by the OS.

## Mandatory controls
1. Signed package repositories; no unauthenticated package sources.
2. Secure Boot compatibility with a signed boot chain where platform firmware permits.
3. LUKS2 encryption is a release requirement. It remains disabled in automated installer modes until GRUB/initramfs unlocking and recovery-key handling are fully tested.
4. Standard user account for daily work; administrator elevation requires authentication.
5. Firewall enabled by default; the public zone drops unmatched inbound traffic and defines no inbound service or port exceptions.
6. AppArmor is enabled in the live boot parameters and installed-system GRUB configuration; its service is enabled in the image. Application sandboxing and explicit permissions are used where supported.
7. Automatic Debian security updates are configured; automatic reboot is disabled so users retain control of restart timing.
8. Security logs with privacy-conscious retention.
9. No telemetry by default; diagnostics must be opt-in and documented.
10. Installer previews every target disk and operation before any modification.
11. Never execute downloaded scripts as root without inspection and integrity verification.
12. Never store credentials or secrets in plaintext configuration or logs.

## Release security
- Pin build dependencies and record versions.
- Generate checksums and sign release manifests.
- Keep release-signing keys offline or in a dedicated protected signing service.
- Separate build credentials from signing credentials.
- Generate an SBOM for each release.
- Scan dependencies and build artifacts.
- Publish a vulnerability reporting and security-update policy.

## Installer safety invariants
- No destructive operation before explicit confirmation.
- Re-read disk layout immediately before modifying partitions.
- Reject ambiguous or changed disk identities.
- Never assume the first disk is the installation target.
- Preserve existing EFI System Partitions during dual boot unless explicitly instructed otherwise.
- Provide a dry-run summary and recovery instructions.

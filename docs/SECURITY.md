# Zenova Security Baseline

Zenova follows a balanced, defense-in-depth security model. Security is a release blocker: a feature is not production-ready merely because its configuration exists.

## Threat model
Protect users against malicious applications, untrusted downloads, network attacks, privilege escalation, tampered updates and accidental data loss. Physical access to an unlocked device, firmware compromise, unknown vulnerabilities and compromised upstream signing systems require additional controls and cannot be fully eliminated by the OS.

## Baseline controls
1. AppArmor enabled at boot; runtime enforcement must be verified.
2. firewalld enabled at boot with the public zone as the default and no unsolicited inbound services.
3. Standard user accounts for daily work; privileged actions require polkit/pkexec or sudo authentication.
4. APT signature verification enabled; unauthenticated and insecure repositories explicitly rejected.
5. Debian package lists refreshed and upgrades downloaded automatically, but installation requires explicit user approval and authentication.
6. No automatic reboot after updates.
7. Kernel hardening sysctl settings for ptrace, dmesg, symlinks, hardlinks, SUID dumps and network redirects.
8. No default remote administration services or open inbound firewall ports.
9. No desktop autorun from removable media; USBGuard enforcement remains pending until device compatibility and recovery are tested.
10. Zenova Security Center reports selected security-control status but does not certify that a system is secure.
11. No telemetry by default; diagnostics must be opt-in and documented.
12. Installer previews target disks and operations; destructive installation must be tested in disposable virtual machines before release.

## Supply-chain controls
- Never permit trusted=yes, AllowUnauthenticated or insecure repository overrides.
- Sign Zenova repository metadata and packages.
- Keep private release-signing keys offline or in a dedicated protected signing service. Never commit them to GitHub, CI artifacts or the ISO.
- Separate build credentials from signing credentials.
- Publish SHA-256 checksums and an SBOM; scan dependencies and build artifacts.
- Report and remediate vulnerabilities before release.

## Boot, encryption and recovery
Secure Boot and LUKS2 installation are not currently production-qualified. Do not claim either is enabled or safe until boot-chain signing, key enrollment, initramfs unlock, recovery-key handling and restore drills have passed. Recovery Center currently provides read-only data access for supported filesystems; it is not a disk repair or malware removal tool.

## Installer safety invariants
- No destructive operation before explicit confirmation.
- Re-read disk layout immediately before modifying partitions.
- Reject ambiguous or changed disk identities.
- Never assume the first disk is the installation target.
- Preserve existing EFI System Partitions during dual boot unless explicitly instructed otherwise.
- Provide a dry-run summary and recovery instructions.

## Verification and release gates
See SECURITY-ARCHITECTURE.md and SECURITY-TEST-PLAN.md. Required runtime checks include AppArmor enforcement, external firewall scans, unsigned/tampered APT rejection, privilege escalation prompts, update consent, USB autorun behavior and recovery drills. A source-level validation pass is not equivalent to runtime qualification.

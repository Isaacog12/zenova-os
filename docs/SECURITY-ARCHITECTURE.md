# Zenova Security Architecture

## Security objective
Zenova uses defense in depth: reduce attack surface, prevent routine users and applications from gaining administrative control, authenticate software, constrain network exposure, and provide recovery paths. No single control makes a computer unhackable. Security qualification requires tests on built images and supported hardware.

## Threat model and limits
The baseline addresses malicious downloads, compromised websites, untrusted local applications, hostile networks, accidental privilege escalation, tampered packages and removable-media risks. Firmware implants, physical attacks against an unlocked device, unknown vulnerabilities and compromised upstream signing infrastructure remain residual risks.

## Required layers

### Boot and platform
- Prefer UEFI Secure Boot when a supported signed boot chain and key-enrollment process are available.
- Secure Boot is not currently qualified; do not advertise it as enabled or supported until tested.
- Keep firmware current and enable firmware setup passwords where appropriate.
- Offer LUKS2 full-disk encryption during installation only after recovery-key handling and initramfs unlock are tested. Current installer encryption is not qualified.

### Accounts and privilege
- Daily work must use a standard user account.
- Administrative operations must go through polkit/pkexec or sudo with authentication.
- Never ship a shared default administrator password or enable remote root login. The live image replaces Debian Live’s shared default password with a per-boot random YESCRYPT credential before greetd starts; it is shown only on the local greeter and stored temporarily in `/run` for the greeter account.
- Do not grant blanket passwordless sudo. Individual narrowly scoped polkit actions require review.
- Lock the screen on idle and require authentication to unlock.

### Application confinement
- AppArmor is enabled at boot and must be verified as active and enforcing after boot.
- Ship profiles only for applications with reviewed, tested profiles. Do not use complain mode as a substitute for enforcement.
- Flatpak permissions should be visible and adjustable; avoid granting broad host filesystem access by default.
- Wine and Waydroid are optional, high-risk compatibility layers. Treat their apps as untrusted and keep them out of privileged workflows.

### Network
- firewalld starts at boot with the public zone as the default and no unsolicited inbound services opened.
- Any future sharing or server feature must request explicit user consent and add a narrowly scoped firewall rule.
- Do not expose SSH, VNC, remote desktop or development servers by default.

### Software supply chain
- APT signature verification stays enabled. Never use trusted=yes, AllowUnauthenticated, or insecure repository overrides.
- Zenova packages must come from signed repository metadata and signed packages.
- Release signing keys stay offline or in a dedicated protected signing service; private keys must never enter Git, CI artifacts or ISOs.
- Separate build and signing credentials, protect release environments, publish checksums and an SBOM.
- Debian security updates may be checked and downloaded automatically, but installation requires user approval and authentication. Reboot is never automatic.

### Removable devices
- Disable desktop autorun and never execute programs from removable media automatically.
- USBGuard tools are included, but the daemon is deliberately disabled by default. Do not auto-trust newly connected USB network or input devices. A deny-by-default policy is pending device allow-list and recovery testing because it could lock out keyboards, mice or network adapters.
- Mount removable storage through udisks with least privilege. Users should scan untrusted files with an installed, updated scanner before opening them.

### Recovery and incident response
- Provide recovery media and read-only data recovery.
- Document offline password recovery, package repair, bootloader repair and reinstall while preserving user data where possible.
- Incident guidance: disconnect networking, preserve logs, avoid entering credentials, use trusted recovery media, rotate credentials from a clean device and reinstall from a verified signed image if system integrity cannot be established.

## Implemented source baseline
- AppArmor, apparmor-utils, firewalld, auditd, USBGuard tools and unattended-upgrades are included in the base package profile.
- auditd is enabled with rules monitoring identity files, sudo/polkit policy, APT trust/configuration, package database and systemd service changes. Local logs are root-owned and rotated; they are not tamper-proof against a compromised root account.
- USBGuard is installed but not enabled until device allow-list enrollment and recovery have been qualified.
- A boot-ordered systemd unit generates a one-boot live-user password after `live-config` and before greetd; if password generation fails, greetd is not allowed to start.
- Kernel and network sysctl hardening is configured.
- APT signature verification is enabled in live-build and hardened with explicit APT settings.
- Firewalld is enabled at boot; the default public zone opens no inbound service.
- Security updates are downloaded for review; unattended installation is disabled to preserve user approval.
- Zenova Security Center provides a read-only status overview, reports audit daemon status and audit log permissions, USBGuard state, declared Flatpak permissions, listening sockets, enabled services, block-device layout, TPM2 availability, Secure Boot state, selected runtime kernel protections and application isolation tools. Interactive permission editing remains pending.
- Windows EXE/MSI helper launches Wine in a bubblewrap namespace with the user home hidden, the Wine prefix writable, and networking disabled unless the user opts in. This is a process sandbox, not a VM, and still needs runtime/escape qualification. Standalone Winetricks is disabled until sandboxed.
- A detailed requirement-by-requirement hardening backlog and qualification status is maintained in SECURITY-HARDENING-REQUIREMENTS.md.

## Qualification gates
Do not mark a control production-ready until the built ISO has been tested. Required tests include:
1. Verify AppArmor is enabled, loaded and enforcing with aa-status; test expected denials and profile regressions.
2. Verify firewalld starts on boot, default zone is public, and no unintended inbound ports are open from another machine.
3. Verify APT rejects unsigned and tampered repositories and accepts valid Debian signatures.
4. Verify standard users cannot perform privileged actions without authentication.
5. Verify updates are downloaded/notified but never installed before explicit approval.
6. Verify no desktop autorun from USB and test USBGuard policy on multiple device types before enabling enforcement.
7. Run static analysis, dependency vulnerability scans, secret scanning, SBOM generation and an independent security review.
8. Test recovery from a failed update and bootloader failure on disposable virtual disks.

## Known gaps
Secure Boot qualification, LUKS installation/unlock, complete polkit policy review, USBGuard enforcement, application permission UI, notification authenticity, recovery drills, external penetration testing and full end-to-end testing remain pending.

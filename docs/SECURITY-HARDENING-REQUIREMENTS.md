# Zenova Security Hardening Requirements

This document records the security requirements adopted for Zenova. A configured control is not considered complete until it has passed build-time checks, runtime tests on supported hardware, and a documented recovery drill.

## 1. Reduce attack surface

- [x] Default firewall zone is public with no unsolicited inbound services.
- [x] No default SSH, VNC, remote desktop or remote administration service is enabled by Zenova.
- [x] Live sessions replace Debian Live's shared default password with a random per-boot YESCRYPT password, shown only on the local greeter; the credential is stored temporarily under /run.
- [x] APT rejects unauthenticated and insecure repositories.
- [x] Security Center now reports listening TCP/UDP sockets and enabled system services for review.
- [x] Add a runtime audit script that checks core control states and common remote-access services, and prints listening sockets for release review.
- [ ] Add a maintained release-time service/socket allow-list and fail builds if unexpected listeners or remote services are enabled.
- [ ] Review kernel drivers and remove only demonstrably unused drivers after hardware coverage testing.
- [ ] Ensure every optional service is disabled until explicitly requested.
- [ ] Prefer Rust for new privileged system components. Existing Python/GTK components must remain unprivileged wherever possible and receive input validation and static analysis.

## 2. Least privilege and isolation

- [x] Daily use is designed around a standard user and authenticated administrative elevation.
- [x] No passwordless sudo rule is shipped by the Zenova sudo policy.
- [ ] Verify the live-session credential service ordering and greeter behavior in a built ISO before release.
- [x] AppArmor is configured at boot; enforcing-mode qualification remains pending.
- [x] Flatpak declared permissions are displayed in Security Center.
- [ ] Add reviewed AppArmor profiles for Zenova components and supported applications.
- [ ] Add permission editing with safe user-scoped Flatpak overrides and clear reset/recovery.
- [ ] Run native Linux applications with per-app confinement; validate portals and device access. Flatpak applications receive Flatpak sandboxing; ordinary Debian packages are not yet individually confined.
- [x] Route the Windows EXE/MSI helper through a bubblewrap namespace, hide the user home and removable-media mountpoints, keep the Wine prefix as its only writable user data, and disable network access unless the user explicitly opts in.
- [ ] Qualify the Wine sandbox on real Wayland/XWayland, audio, graphics, networking and file-import workflows; a namespace is not a VM and is not yet independently escape-tested.
- [ ] Run Android applications in Waydroid isolation with restricted shared folders, clipboard, networking and device access.
- [ ] Do not claim a sandbox boundary until escape tests and regression tests pass.

## 3. Secure boot chain

- [ ] Establish a signed UEFI bootloader, kernel and module signing pipeline.
- [ ] Support Secure Boot key enrollment and recovery without disabling verification silently.
- [ ] Add TPM-backed measured-boot reporting and document attestation limitations.
- [ ] Test firmware updates, bootloader updates and key rotation.
- [ ] Keep dual-boot operating systems from accessing Zenova data by enabling encryption; explain that another OS may still access unencrypted shared partitions and EFI data.

## 4. Encryption and credentials

- [x] Installer packages include LUKS tooling.
- [x] Security Center reports block-device/filesystem layout and TPM2 enrollment capability.
- [ ] Implement and qualify LUKS2 encryption in Calamares, including encrypted root, swap policy and initramfs unlock.
- [ ] Provide a recovery key and tested offline recovery process; never make TPM-only unlock the sole recovery path.
- [ ] Use established cryptographic libraries and kernel cryptographic interfaces; never implement custom cryptography.
- [ ] Ensure password hashing is delegated to supported system account tooling using yescrypt/Argon2id as appropriate; do not invent a password-storage format.
- [ ] Audit secrets handling, crash dumps, logs and temporary files.

## 5. Kernel hardening

- [x] Configure ASLR, restricted dmesg and kernel pointers, ptrace restrictions, unprivileged BPF restrictions, protected links/files and network redirect protections.
- [x] Security Center reports selected runtime sysctl values and CPU vulnerability status.
- [ ] Verify NX/DEP, stack protector and compiler hardening flags for all native packages.
- [ ] Enable kernel lockdown where supported by a verified Secure Boot chain.
- [ ] Sign out-of-tree modules; reject unsigned modules when platform policy supports it.
- [ ] Review syscall restrictions per sandbox rather than globally disabling syscalls needed by hardware and applications.
- [ ] Restrict /proc visibility where compatible with the desktop and diagnostic tooling.

## 6. Updates and supply chain

- [x] APT signature verification is enforced; insecure repositories are rejected.
- [x] Package lists and upgrade downloads are scheduled; unattended installation and automatic reboot are disabled.
- [ ] Create a dedicated Zenova repository with signed Release/InRelease metadata and protected signing keys.
- [ ] Verify Zenova release signatures before offering an update.
- [ ] Implement staged, atomic system updates with rollback and boot-health confirmation.
- [x] Provide local desktop notifications based only on cached APT simulation metadata; notifications cannot install packages.
- [x] Recheck the reviewed package plan immediately before privileged installation and require renewed approval if the plan changes.
- [ ] Add a dedicated Zenova signed release manifest and bind notifications to its verified metadata.
- [ ] Generate SBOMs, dependency vulnerability reports, provenance and checksums for every release.
- [ ] Never store release-signing private keys in source control, normal CI runners or ISO images.

## 7. Network

- [x] Default public firewall zone has no unsolicited inbound services.
- [x] TLS certificate and peer verification are enabled for APT HTTPS transports.
- [ ] Add an opt-in encrypted DNS resolver with clear fallback and captive-portal handling.
- [ ] Require TLS 1.3 for Zenova-controlled endpoints where supported; retain compatibility for applications and external services that are outside Zenova's control.
- [x] Harden IPv4/IPv6 source-route and redirect settings in sysctl defaults.
- [ ] Add tests for DNS leaks, firewall transitions between trusted/untrusted networks and IPv4/IPv6 parity.

## 8. Detection and testing

- [x] auditd is enabled and watches identity, privilege, package and service configuration.
- [x] Document initial incident response procedures for suspected compromise, lost devices, failed updates, bootloader failure and suspicious USB devices; practical recovery drills remain pending.
- [x] Security Center reports audit service state, firewall state, listeners, enabled services, encryption layout, TPM availability, Secure Boot and selected kernel protections.
- [ ] Protect audit logs against ordinary-user tampering and forward critical events to a separate protected destination only with user consent.
- [x] Add Bandit high-severity analysis for security-sensitive Python and ShellCheck for security-sensitive shell scripts to CI.
- [x] Add a repository secret scanner for common private-key and credential patterns to CI.
- [ ] Add dependency vulnerability scanning and SBOM generation to CI.
- [ ] Fuzz Zenova parsers and privileged interfaces; use AFL++ for native parsers and syzkaller only in isolated kernel-testing infrastructure.
- [ ] Run automated sandbox escape and privilege-boundary tests.
- [ ] Commission an independent penetration test before public release and remediate critical/high findings.
- [ ] Publish a security response policy and vulnerability reporting contact.

## Current release status

The current implementation is an early source-level baseline, not a hardened release. Secure Boot, LUKS installation, measured boot, atomic rollback updates, application sandbox enforcement, encrypted DNS, tamper-resistant audit storage, fuzzing and external penetration testing are not complete. The ISO and runtime behavior still require successful CI and disposable-VM/hardware qualification.

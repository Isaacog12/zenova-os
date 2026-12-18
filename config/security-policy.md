# Zenova Default Security Policy

This file defines target security requirements. It is not an implementation
attestation: each control must be separately evidenced in the shipped image
and runtime tests before it is described as implemented.

- Firewall enabled; deny unsolicited inbound connections.
- AppArmor enabled where profiles are available.
- Support signed Secure Boot chain where platform firmware permits.
- Authenticated package repositories only.
- No telemetry by default.
- Standard daily user; administrator elevation only when needed.
- Remote access disabled unless explicitly enabled.
- Screen lock is a required policy control. This branch does not configure a custom idle timeout; the effective GNOME lock behaviour must be verified from a booted image.
- Removable media must never auto-execute content.

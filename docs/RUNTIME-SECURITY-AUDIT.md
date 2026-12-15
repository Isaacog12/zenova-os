# Zenova Runtime Security Audit

Run this on a booted Zenova test installation:

```bash
bash scripts/audit-attack-surface.sh
```

The report checks whether firewalld and auditd are active, whether AppArmor is enabled, and whether common remote-access services are enabled. It also prints listening sockets and active firewall zones for human review.

For a release candidate, run:

```bash
sudo bash scripts/audit-attack-surface.sh --strict
```

Strict mode fails if a baseline control is unavailable or a listed remote-access service is enabled. A passing result is not a penetration test and does not prove that every listening socket is safe. Review every socket, enabled service, firewall rule, and installed package against the release's documented allow-list.

Do not enable USBGuard default-deny, global kernel module lockdown, or Secure Boot enforcement until recovery media, input devices, networking, graphics, and supported firmware have been tested on representative hardware.

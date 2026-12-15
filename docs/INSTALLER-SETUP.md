# Zenova first-install setup

## Intended guided flow

1. Create the first local user (full name and Linux username).
2. Set and confirm a password.
3. Select an IANA time zone.
4. Detect network interfaces and offer NetworkManager-based Wi-Fi/Ethernet setup.
5. Detect CPU, memory, graphics, disks and network interfaces.
6. Review a final summary before installation.
7. Run post-install runtime checks and record their results.

## Current implementation boundary

The setup module in `installer/setup.py` validates account fields, enumerates time zones,
and gathers read-only network and hardware information. The GTK4 `setup_wizard.py` exposes
these steps in a guided five-page interface and produces a sanitized setup summary. The
password is held only in the running wizard and is never returned or persisted in the summary.

**The GTK4 setup wizard is not the disk installer.** It remains a preview-only
first-run assistant for setup preferences and a sanitized summary; it does not
create the installed account or apply the password/time zone. The actual disk
installer is Calamares, configured in the live image and launched from Zenova
Live Welcome. Calamares performs partitioning, account creation, filesystem
deployment and bootloader installation through its configured modules, but
that complete flow has not yet passed QEMU or physical-disk qualification.
Do not treat the installer as production-ready until those tests pass.

Network passwords must be handled only in memory and passed directly to NetworkManager;
they must never appear in logs, command output, saved plans or the final summary.
The final confirmation must clearly identify destructive disk operations and require
a separate explicit confirmation. Hardware detection must not automatically install
proprietary or third-party drivers.

## Runtime qualification

- Unit tests cover account validation, password confirmation, time-zone input and
  password exclusion from the summary.
- CI syntax and unit tests are necessary but not sufficient.
- Runtime testing requires QEMU with disposable UEFI virtual disks and a booted ISO.
- Hardware qualification must include wired networking, Wi-Fi, AMD/Intel graphics,
  audio, touchpad, suspend/resume and low-memory systems.

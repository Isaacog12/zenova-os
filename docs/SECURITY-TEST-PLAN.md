# Zenova Security Test Plan

Run only in disposable virtual machines or dedicated test hardware. Do not test destructive disk or boot changes on a user's daily-use computer.

## Build-time checks
- Parse all configuration and XML files.
- Run shell syntax checks and Python compilation.
- Scan repository and build artifacts for credentials and private keys.
- Generate an SBOM and scan package dependencies.
- Verify release artifacts have SHA-256 checksums.

## Runtime checks
- AppArmor: aa-enabled and aa-status; verify expected profiles are loaded in enforce mode.
- Firewall: firewall-cmd --state, firewall-cmd --get-active-zones and firewall-cmd --list-all; scan the VM from a second VM and confirm no unexpected inbound ports.
- APT: verify valid signed Debian metadata works and unsigned/tampered test repositories are rejected.
- Live credentials: boot twice and verify the live account receives a different random YESCRYPT password each boot, greetd waits for generation, the password is visible only to the local greeter, and the temporary secret is not stored persistently.
- Windows sandbox: verify the Wine process cannot read the host home or removable-media mounts, cannot write outside its prefix, has no network by default, and receives network access only after consent. Test display/audio/graphics compatibility and perform sandbox escape testing before enabling this workflow for release.
- Privileges: confirm standard user cannot use sudo/pkexec without successful authentication.
- Updates: confirm refresh/download/notification works, and no package is installed before explicit approval.
- USB: confirm no autorun; qualify any USBGuard policy against keyboard, mouse, storage and network adapters before enabling it.
- Recovery: simulate interrupted package configuration and failed bootloader update on disposable virtual disks.

## Release gate
A passing source validator is not a passing runtime security test. A release must have reproducible build evidence, signed artifacts, a reviewed threat model, no unresolved critical/high findings without an approved mitigation, and documented recovery instructions.

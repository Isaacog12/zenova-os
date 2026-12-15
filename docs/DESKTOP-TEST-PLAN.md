# Zenova Desktop Test Plan

This plan distinguishes source-level checks from tests that require a running graphical session. A green syntax check is not proof that the desktop works end-to-end.

## Automated checks

- `bash scripts/validate-desktop.sh`: package presence, JSON/XML syntax, Waybar/labwc bindings, Python compilation and preference persistence.
- `python3 -m unittest discover -s tests -v`: settings migrations, validation, accessibility defaults and installer safety tests.
- `bash scripts/validate-security.sh`: security configuration invariants.
- `bash scripts/build-zenova-deb.sh 0.1.0~ci dist/packages`: package creation and metadata inspection.
- GitLab pipeline `.gitlab-ci.yml`: runs source/package validation, publishes the signed APT archive on protected version tags, builds the live ISO and now validates the boot catalog plus every SquashFS block before upload.

## Graphical virtual-machine checks

After the CI runner is available, boot the generated ISO in QEMU and verify:

1. The live image reaches the graphical gtkgreet screen, authenticates the temporary Live user and starts labwc.
2. The Zenova Live Welcome window opens automatically and its Install Zenova action starts Calamares.
3. Waybar, Mako, wallpaper and the Zenova dock start without fatal errors.
3. The launcher opens, searches apps, and launches selected applications.
5. Dock indicators appear and disappear as apps start and close; magnification animates unless reduced motion is enabled.
6. The workspace switcher changes among Home, Work, Play and Focus.
7. Notification history lists dismissed alerts and Restore brings the latest one back.
8. Theme, accent, high contrast, text scaling and wallpaper preferences persist after logout/login.
9. Control Center remains usable at compact and standard display sizes.
10. The top-bar power control opens the themed power menu with lock, logout, sleep, restart and shutdown. Verify actual suspend/resume on physical hardware.

## Physical-hardware acceptance

QEMU cannot certify laptop-specific Wi-Fi, Bluetooth, audio, touchpad, brightness keys, GPU acceleration, suspend/resume or external display support. These require a real laptop and a USB Live Mode test. Disk installation remains a separate release gate. Calamares is the configured disk installer; the separate GTK storage-plan preview is read-only. Neither Calamares nor the graphical live flow has passed end-to-end installation testing yet.

## Current qualification state

- The graphical greeter, Live Welcome, power menu and ISO integrity gates are committed on GitHub `main`.
- GitLab CI is the authoritative validation and ISO build route; the GitLab mirror and a successful pipeline for these latest changes have not been verified from this session.
- No fresh ISO artifact or successful end-to-end runtime test is being claimed.
- No current desktop runtime, QEMU boot or physical-hardware test has passed. Do not treat implementation checkmarks as runtime qualification.


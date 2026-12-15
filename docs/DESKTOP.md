# Zenova desktop engineering baseline

## Current implementation target

The first graphical milestone uses Debian 13 packages:
- labwc: lightweight Wayland compositor
- waybar: panel and status modules
- wofi: application launcher
- foot: terminal
- Thunar: file manager
- greetd + tuigreet: login manager and text-mode greeter
- PipeWire + WirePlumber: audio session
- XDG desktop portals: screen sharing and desktop integration
- NetworkManager applet and Blueman: network and Bluetooth controls

This is an initial integration baseline, not a finished custom desktop shell. Zenova-specific settings, utilities, accessibility, power management, session lifecycle and visual polish will be developed on top of it.

## Profiles

The desktop is a separate live-build package list at
`config/package-lists/zenova-desktop.list.chroot`. The minimal base package
list remains available for recovery and low-resource images.

## User defaults

Skeleton configuration is installed under `/etc/skel/.config` and copied to
new users by normal account creation. Session autostart is intentionally
fault-tolerant: an optional tray helper must not prevent the compositor from
starting.

## Security and operational requirements

- Do not run the desktop session as root.
- Keep polkit authentication interactive for privileged operations.
- Do not add passwordless administrative commands.
- Keep the firewall enabled and expose no remote services by default.
- Portal and screen-sharing permissions must be user-mediated.
- The greeter must not permit automatic login on an installed system.
- Validate the greetd account and session startup in a VM before release.
- Test with software rendering and without a discrete GPU.

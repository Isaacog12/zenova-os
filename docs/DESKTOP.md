# Zenova desktop engineering baseline

## Current implementation target

The first graphical milestone uses Debian 13 packages:
- labwc: lightweight Wayland compositor
- waybar: panel, workspace/taskbar and system status modules
- wofi: application launcher
- foot: terminal
- Thunar with GVfs: file manager and removable-media integration
- greetd + tuigreet: login manager and text-mode greeter
- PipeWire + WirePlumber: audio session
- XDG desktop portals: desktop integration, screen sharing and portal permissions
- NetworkManager applet and Blueman: network and Bluetooth controls
- swayidle + swaylock: idle screen locking
- GNOME Software with Debian and Flatpak plugins: application center
- Zenova Control Center: first Zenova-owned GTK4 system overview and quick-action utility
- Calamares: configured graphical installer with manual partition selection
- Zenova Storage Plan Preview: separate, read-only developer diagnostic

A branded SVG icon and wallpaper are installed under the system icon and background
directories. The session uses a dark Adwaita base theme with a Zenova color palette.

This is an initial integration baseline, not a finished custom desktop shell.
Zenova-specific settings, accessibility, power management, session lifecycle,
software-center integration and visual polish will continue to be developed.

## Profiles

The desktop is a separate live-build package list at
`config/package-lists/zenova-desktop.list.chroot`. The minimal base package
list remains available for recovery and low-resource images.

## User defaults

Skeleton configuration is installed under `/etc/skel/.config` and copied to
new users by normal account creation. Session autostart is intentionally
fault-tolerant: an optional tray helper must not prevent the compositor from
starting. Greetd starts a small Zenova session wrapper that sets Wayland desktop
environment variables before launching labwc. The session starts lxpolkit for
interactive privilege authentication, creates standard user folders, starts
the panel and notification daemon, and locks the session after an idle timeout.

## Security and operational requirements

- Do not run the desktop session as root.
- Keep polkit authentication interactive for privileged operations.
- Do not add passwordless administrative commands.
- Keep the firewall enabled and expose no remote services by default.
- Portal and screen-sharing permissions must be user-mediated.
- The greeter must not permit automatic login on an installed system.
- Validate the greetd account and session startup in a VM before release.
- Test with software rendering and without a discrete GPU.
- Confirm suspend/resume, lid close, battery reporting and external display behavior.

## Installer status

The desktop launchers start Calamares. Its configuration is experimental and
has not yet passed a complete QEMU install/dual-boot test. The separate Zenova
Storage Plan Preview is read-only and never modifies disks. Do not install this
pre-alpha build on a physical disk until the documented virtual-machine tests
have passed.

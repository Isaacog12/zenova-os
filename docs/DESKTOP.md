# Zenova desktop engineering baseline

## Current implementation target

The first graphical milestone uses Debian 13 packages:
- labwc: lightweight Wayland compositor
- Waybar: floating bottom dock with pinned applications, open-window icons and system status
- Zenova Launchpad: GTK4 searchable grid of installed desktop applications
- Foot: terminal
- Thunar with GVfs: file manager and removable-media integration
- greetd + tuigreet: login manager and text-mode greeter
- PipeWire + WirePlumber: audio session
- XDG desktop portals: desktop integration, screen sharing and portal permissions
- NetworkManager applet and Blueman: network and Bluetooth controls
- swayidle + swaylock: branded lock screen using the active wallpaper, clock and unlock indicator; automatic idle locking
- GNOME Software with Debian and Flatpak plugins: application center
- Zenova Control Center: GTK4 system overview, hardware/security panels and wallpaper controls
- Calamares: configured graphical installer with manual partition selection
- Zenova Storage Plan Preview: separate, read-only developer diagnostic

## Dock and application launcher

The bottom Waybar panel is styled as a floating, rounded dock. It includes:
- Zenova Launchpad shortcut
- Pinned Files, Browser, Software Center and Terminal shortcuts
- Running application icons through Waybar's taskbar module
- Network, audio, Bluetooth, battery, clock and tray indicators

The Launchpad is a GTK4 application grid populated from installed desktop-entry
applications. It provides live text filtering and launches applications through
their desktop application metadata. Press Super+D or Super+Space, or click the
Zenova icon in the dock, to open it.

The dock and Launchpad use GTK/Waybar hover transitions and rounded surfaces.
Labwc does not currently provide a custom macOS-style window-animation engine;
full compositor-wide window animations are not claimed in this development build.

## Wallpapers and appearance

Zenova includes branded dawn, day, dusk and night SVG wallpapers. The wallpaper
service selects a theme from the local clock:
- Dawn: 05:00–07:59
- Day: 08:00–16:59
- Dusk: 17:00–19:59
- Night: 20:00–04:59

Automatic mode is the default. Users can choose Automatic, Dawn, Day, Sunset or
Night in Control Center > Appearance, or from the Labwc desktop menu. The
selection is stored under the user's configuration directory. No network access
is required for wallpaper changes.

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
the dock and notification daemon, starts the time-aware wallpaper service and
locks the session after an idle timeout. The lock screen uses the currently
selected wallpaper with a clock and unlock indicator.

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

# Zenova Desktop Experience

## Architecture

Zenova now targets GNOME Shell + Mutter. The former labwc/Waybar/Wofi session is not an accepted fallback. See [ARCHITECTURE.md](ARCHITECTURE.md) for the architecture decision and known gaps.

## Current foundation in this branch

- GNOME Shell and Mutter provide the Wayland compositor and integrated shell.
- Dash to Dock is configured as a floating, autohiding dock with 64 px base icons and magnification.
- Blur My Shell and AppIndicator provide baseline shell effects and tray compatibility.
- Nautilus is the file manager.
- Inter and Papirus are the open font/icon foundations.
- GNOME Software is included with Debian and Flatpak support.
- The original Zenova dawn/day/dusk/night wallpapers are retained. The wallpaper service now applies them through GNOME settings rather than swaybg.

## Visual target

The required target is a macOS-equivalent interaction and layout experience using original Zenova artwork and open assets. Stock GNOME is only the compositor/shell foundation, not the finished interface. Zenova-owned extensions must provide the 24 px menu bar, app menu bridge, Launchpad, Control Centre, Notification Centre, traffic-light window chrome, dock behaviour and keyboard mappings.

## Acceptance

Static validation is not visual acceptance. The desktop is not release-ready until the QEMU visual suite records screenshots for the menu bar, dock, Launchpad, window controls, Control Centre, Notification Centre, file manager, workspaces and search at representative resolutions. Animation frame pacing must be measured rather than assumed.

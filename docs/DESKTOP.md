# Zenova Desktop Experience

## Architecture

Zenova targets GNOME Shell + Mutter. The former labwc/Waybar/Wofi session is
not an accepted fallback. See [ARCHITECTURE.md](ARCHITECTURE.md).

## Current foundation in this branch

- GNOME Shell and Mutter provide the Wayland compositor and integrated shell.
- Dash to Dock is configured as a floating, autohiding dock with 64 px base
  icons and magnification.
- Blur My Shell and AppIndicator provide baseline shell effects and tray
  compatibility.
- Nautilus is the file manager.
- Inter is the selected font. WhiteSur is the selected icon theme and
  WhiteSur-cursors is the selected pointer theme; Papirus is not selected or
  included in the active desktop package profile.
- GNOME Software is included with Debian and Flatpak support.
- Original Zenova dawn/day/dusk/night wallpapers are retained. The wallpaper
  service applies them through GNOME settings.

## Zenova utilities in source

The branch includes a Zenova Control Centre, searchable Launchpad, time-aware
wallpaper service and GTK4 APT Update Manager. Their source/configuration is
present, but they have not yet been visually or interactively accepted from a
booted ISO.

## Visual target

The required target is a macOS-equivalent interaction and layout experience
using original Zenova artwork and open assets. Stock GNOME is only the
compositor/shell foundation, not the finished interface. Zenova-owned
components still need to provide the custom menu bar, app menu bridge,
Launchpad polish, Control Centre, Notification Centre, traffic-light window
chrome, dock behaviour and keyboard mappings.

## Evidence and acceptance

**PROVEN BY CI (static only):** the desktop foundation validator and WhiteSur
icon validator passed on commit
`dabc781534cef4ef1944a98092241cb3bdc12253`.

This is not visual acceptance. The desktop is not release-ready until a
successful ISO boots in QEMU and screenshots verify the dock, Launchpad,
window controls, Control Centre, Notification Centre, file manager,
workspaces and search at representative resolutions. Animation frame pacing
must be measured rather than assumed.

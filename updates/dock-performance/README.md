# Zenova dock component

This Debian package delivers the balanced Dash2Dock profile and the Dock page in Zenova Control Center. The settings page writes directly to the Dash2Dock Lite user settings and applies changes immediately.

## Release channel

- Source branch: `main`
- Release tag: `zenova-dock-update` (GitHub prerelease)
- Package: `zenova-dock-performance`
- Current target version: `1.0.4`
- Includes compact 40 px dock defaults, smooth hover magnification, launch animation, and configurable icon size, magnification, bounce, spacing, padding, auto-hide, animation toggles and trash icon.
- The publishing workflow builds the Debian package, records its SHA-256 checksum, and uploads both assets to the prerelease.
- Zenova Update Manager verifies the GitHub Releases API SHA-256 digest before requesting administrator approval to install the package.

## Existing installations

The package updates `/usr/lib/zenova/control_center.py` in place. The existing Control Center launcher already points to that file, so supported installations do not need a new ISO. The GNOME Shell session may need to be logged out and back in for dock profile changes to reload.

The package expects the existing Zenova Update Manager and Dash2Dock Lite extension. Older images without the compatible updater need a bootstrap update or refreshed ISO.

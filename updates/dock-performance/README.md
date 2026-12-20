# Zenova Settings and dock component

This Debian package updates the Zenova Control Center and installs its application-menu launcher as **Zenova Settings**. The launcher starts `/usr/lib/zenova/control_center.py` rather than the separate GNOME Settings application.

## Release channel

- Source branch: `main`
- Release tag: `zenova-dock-update` (GitHub prerelease)
- Package: `zenova-dock-performance`
- Package version source of truth: `DEBIAN/control`
- Includes the Zenova Settings launcher, Control Center and live Dash2Dock Lite controls.
- The publishing workflow builds the Debian package, records its SHA-256 checksum, and uploads both assets to the prerelease.
- Zenova Update Manager verifies the GitHub Releases API SHA-256 digest before requesting administrator approval to install the package.

## Existing installations

The package updates the Control Center and installs the matching desktop launcher. Open **Zenova Settings** from the applications menu; the separate GNOME **Settings** application remains available for GNOME-specific pages such as Wi-Fi, Bluetooth and display configuration. No ISO rebuild is required for supported installations.

The package expects the existing Zenova Update Manager and Dash2Dock Lite extension.

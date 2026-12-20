# Zenova dock performance component

This Debian package is built and published by the dock component update workflow. The installed Zenova Update Manager fetches the versioned GitHub Release asset, verifies its SHA-256 digest, and requests administrator approval before installing it.

## Release channel

- Source branch: `main`
- Release tag: `zenova-dock-update` (GitHub prerelease)
- Package: `zenova-dock-performance`
- Current target version: `1.0.3`
- Profile: compact 40 px icons, subtle hover magnification, launch animation and click bounce, with automatic animation frame-rate selection.
- The publishing workflow validates the updater Python syntax, builds the Debian package, records its SHA-256 checksum, and uploads both package and checksum to the prerelease.
- A system must already contain the compatible Zenova Update Manager and the baseline `zenova-dock-performance` package (version `1.0.0`) to receive this component update. Older images without that updater require a bootstrap or a refreshed ISO.

The release workflow is triggered by changes under this directory.

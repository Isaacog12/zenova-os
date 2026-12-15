# Application compatibility

Zenova uses native Linux packages and Flatpak as its primary application paths.

## Linux
- Debian packages through APT.
- Flatpak through GNOME Software's Flatpak plugin.
- AppImage files can be run with FUSE 3 and the Debian 13 `libfuse2t64`
  compatibility library for older AppImage runtimes; extraction is a fallback.

## Windows
Wine is an optional, user-installed compatibility layer. Run
`sudo bash scripts/install-windows-compat.sh` from a source checkout to install
Wine and Winetricks on a Debian-based Zenova system. Initialize Wine as the
normal desktop user with `wineboot --init`; never run Wine as root.

Compatibility is application-specific. Windows kernel drivers, anti-cheat
systems, some DRM, and some Microsoft Store/UWP applications are not expected
to work. Proton is primarily a Steam gaming runtime and is not a universal
Windows application installer.

## Android
Waydroid is an optional Android container. Debian 13 (Trixie) provides it
through the official `trixie-backports` repository. Run
`sudo bash scripts/install-android-compat.sh` to enable that repository,
install Waydroid, check binder support and initialize the Android image. The
image download can be large. The script warns on systems with less than 6 GiB
RAM; Waydroid is not installed by default on 4 GiB systems.

Android support depends on binder/binderfs, graphics integration, session setup
and the APK's CPU architecture. ARM-only APKs may not run on amd64 without an
additional translation layer. Google Play services are not included.

## Compatibility policy
Compatibility layers must be opt-in, sandboxed where practical, and clearly
labelled as best-effort. They must not weaken the host security policy or run
untrusted applications with administrator privileges.

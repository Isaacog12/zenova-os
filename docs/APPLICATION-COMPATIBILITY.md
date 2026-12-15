# Zenova Application Compatibility

Zenova uses native Linux packages as its primary application format. Compatibility
layers are optional tools, not promises that every Windows or Android application
will work.

## Linux applications

- GNOME Software is the graphical application catalogue.
- Debian APT packages are provided by the Debian repositories configured by the
  installed system. GNOME Software's Debian plugin provides graphical install,
  update and removal where package metadata supports it.
- Flatpak support is included in the image profile. A Flathub remote must be
  deliberately configured before Flathub applications are offered.
- Package operations require normal system authorization. Never add
  `trusted=yes`, disable APT signature checks, or run arbitrary downloaded
  install scripts as root.

## Windows applications

The first optional integration is Wine. The `zenova-windows-app` helper
supports EXE and MSI workflows in a per-user Wine prefix at
`~/.local/share/zenova/wine-prefix`. It requires bubblewrap, hides the user's
home and removable-media mountpoints from the Windows process, keeps the Wine
prefix as the only writable user data, and disables network access unless the
user explicitly allows it. The selected installer is copied into the isolated
prefix before launch. Standalone Winetricks is disabled until it has an equally
confined workflow. The sandbox still requires runtime qualification and is not
a virtual machine or a guarantee against sandbox escapes. Users must only run
installers they trust.

Winetricks is an optional helper for installing Windows runtime components into
a Wine prefix; it does not guarantee application compatibility. There is no
central compatibility database yet. Compatibility reports must record the
application/version, Zenova version, Wine version, hardware/GPU, outcome and
known limitations.

## Android applications

Waydroid is not enabled by default. It requires a compatible kernel binder
interface, working graphics acceleration, sufficient memory and a supported
Waydroid image/service. The installer, APK workflow and app-launch integration
remain disabled until package sourcing, hardware checks and a clean install/
removal lifecycle are implemented and tested. An APK file alone is not enough
to establish compatibility.

## Validation status

No Windows or Android application has passed Zenova's end-to-end compatibility
test matrix yet. Do not advertise universal EXE, MSI or APK support. The test
plan must include clean install, launch, graphics, audio, networking, file
access, update, uninstall and failure recovery.

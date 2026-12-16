# Zenova Product and Desktop Experience Specification

**Product:** Zenova OS  
**Tagline:** A New Era of Computing.  
**Status:** Approved product requirements; implementation and release qualification are ongoing.  
**Base:** Debian 13 (Trixie), amd64, systemd and Wayland.

This document records the approved product decisions. It is a requirements baseline, not a claim that every feature is implemented or release-ready.

## Product direction

Zenova is a friendly, fast laptop operating system with the ease of use associated with Windows and an original visual language inspired by macOS. Zenova must have its own identity; it must not copy Apple's trademarks, artwork, proprietary assets or branding.

The underlying Linux technology should remain unobtrusive for everyday users while remaining accessible to advanced users.

## Approved technical decisions

- Build a custom Zenova desktop shell.
- Use the existing lightweight Wayland compositor as the initial window-management foundation; do not write a new compositor.
- Support Linux applications and terminal package installation, Windows `.exe`/`.msi` applications through optional Wine/Proton compatibility, and Android APKs through an optional compatible runtime and guided installation interface. Clearly label compatibility limits; do not promise that every application works.
- Updates notify the user and require the user's choice before installation.
- Balanced security: secure defaults without unnecessarily blocking legitimate user workflows.
- Provide a guided first-run setup experience.
- Provide a guided extracted-ISO setup path for supported Windows and Linux hosts, with a Windows `.exe` launcher and a Linux launcher. The launcher must verify the image checksum, explain the reboot/live-install process, and must not perform destructive disk operations itself.

## Desktop experience requirements

### Layout and interaction
- macOS-inspired top menu bar with Zenova menu, application menus, network, Bluetooth, battery, sound, date/time, notifications and Control Center access.
- Bottom dock with magnification, running-app indicators and configurable auto-hide.
- Dock placement and visibility preferences must be user-configurable.
- Hybrid Zenova launcher combining an application grid/Launchpad experience with a searchable Start-style launcher.
- Windows-familiar pointer behaviour: left click selects/activates; right click opens context menus; double-click opens desktop items; single-click dock icons launches or focuses applications.
- macOS-inspired window controls, rounded surfaces, restrained shadows and optional smooth transitions.
- Virtual desktops/workspaces and application switching.
- User-selectable desktop icons and desktop cleanliness preferences.

### Visual identity
- Default dark appearance.
- Original Zenova visual system using midnight surfaces, electric-violet primary accent, sky-blue highlights and silver/neutral text.
- Original Zenova wallpaper, icon family, system sounds, boot animation, login and lock screens.
- Additional themes may be installed without overwriting or damaging the official Zenova theme.
- Accessibility, reduced-motion and contrast settings must be considered alongside visual polish.

### System interfaces
- Control Center with quick Wi-Fi, Bluetooth, brightness, sound, dark-mode and related controls.
- Notification centre with grouped notifications and Do Not Disturb.
- Central Settings application for network, display, sound, power, users, security, updates and personalization.
- File manager defaults to a Finder-inspired layout and offers an alternate Windows Explorer-like layout.
- Guided first-run setup for account, password, language, keyboard, theme, privacy and relevant hardware preferences.

## Included applications

The planned first-party/default application set includes:
- File Manager
- Web browser, including Google Chrome where official distribution and licensing permit
- Graphical App Store
- Settings and Control Center
- Text Editor
- Calculator
- Screenshot Tool
- Image Viewer
- Media Player
- System Monitor
- Terminal
- Software Updater

The App Store should support native Debian packages and Flatpak, and provide AppImage support where safely packaged. Windows and Android entries must show compatibility/runtime requirements and must not imply universal compatibility.

## Performance and hardware goals

- Target laptops with 4 GB RAM or more.
- Prioritize responsiveness, low idle memory use, quick startup and minimal background services.
- Use hardware acceleration when available and retain a tested software-rendering fallback.
- Allow reduced-motion or lower-effects mode on weaker hardware.
- Treat Wine/Proton and Android runtimes as optional because they can consume significant memory and may require hardware/kernel capabilities.
- Do not claim broad hardware compatibility until tested on a documented hardware matrix.

## Update, security and recovery requirements

- User notification and explicit user choice before installing updates.
- Separate security, application, feature and major-release update information.
- Preserve user data, desktop preferences, installed themes and supported application settings across updates.
- Version Zenova-owned desktop components and configuration schemas.
- Migrate configuration explicitly when schemas change; never silently overwrite user preferences.
- Verify repository metadata and package signatures; document signing-key rotation and recovery.
- Test updates before publication, including interrupted-update and rollback/recovery scenarios.
- Keep security defaults, AppArmor, firewall, least privilege and interactive authorization.
- Provide a recovery path for failed upgrades. Do not describe rollback as guaranteed until the selected filesystem/update mechanism is implemented and tested.

## Installer and release safety

- Preserve the existing working Live USB baseline while developing.
- Develop desktop and installer changes on feature branches; promote only after validation.
- Installer must clearly distinguish Live Mode from installation.
- Disk discovery and planning remain read-only until destructive installation functionality is independently implemented and tested.
- Never partition, format, encrypt, resize or overwrite a disk without explicit confirmation of the exact operation and target.
- Test destructive installer paths only against disposable virtual disks until release qualification.
- Keep the booted Live ISO/Calamares installer distinct from host-side extracted-ISO launchers; host-side launchers must never silently partition, format or overwrite disks.
- Do not label the OS ready for general use until boot, hardware, installer, update, security and recovery release gates pass.

## Implementation principles

1. Prefer small, reviewable changes over broad rewrites.
2. Keep the custom shell modular: menu bar, dock, launcher, control center, notifications, workspace controls and settings.
3. Use stable Wayland protocols where possible and document compositor-specific dependencies.
4. Keep the shell responsive and avoid unnecessary always-running services.
5. Add automated checks for configuration syntax, package presence, component startup and preference migration.
6. Keep product requirements, roadmap checkboxes and release claims honest and synchronized with tested reality.

## Release gates

A feature is not complete merely because its files exist. It must pass appropriate automated tests and runtime checks. The final release requires:
- Boot and login tests in Live Mode and an installed system.
- Mouse, keyboard, touchpad, display, audio, Wi-Fi, Bluetooth, power and suspend/resume tests.
- 4 GB memory and software-rendering performance tests.
- App Store, native app, Flatpak and compatibility-runtime tests.
- Update notification, user consent, signature verification, preference migration and recovery tests.
- Installer safety and data-preservation tests on disposable virtual disks.
- Checksums, signed release metadata, vulnerability review and documented known limitations.

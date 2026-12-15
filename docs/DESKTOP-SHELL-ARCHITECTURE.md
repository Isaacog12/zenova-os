# Zenova Desktop Shell Architecture

**Status:** Active implementation. The initial shell, Waybar panel, GTK4 dock/launcher/Control Center, versioned settings, wallpaper helper, notification controls and taskbar module exist in source. Runtime qualification is still pending.

## 1. Foundation

Keep Debian 13, systemd, Wayland and labwc as the initial low-memory compositor/session foundation. labwc manages windows and delegates desktop surfaces such as panels, docks and notifications to client applications. This separation lets Zenova own the user experience without maintaining a new compositor.

Use GTK4 for Zenova-owned graphical components initially, with GTK4 Layer Shell for Wayland panel/dock/overlay surfaces. Debian 13 Trixie provides the GTK4 Layer Shell introspection package `gir1.2-gtk4layershell-1.0` for amd64. The package must be included and verified in the image build before the shell is enabled by default.

## 2. Component boundaries

Keep components modular and independently restartable:

- **zenova-shell-session:** starts and supervises the desktop shell components for the logged-in user; never runs as root.
- **zenova-panel:** top menu bar, application menus, clock, network/audio/battery indicators and Control Center entry point.
- **zenova-dock:** pinned/running application launchers, configurable position and auto-hide, hover feedback and magnification.
- **zenova-launcher:** searchable hybrid launcher/application grid with desktop-entry discovery.
- **zenova-control-center:** system settings and quick controls; privileged operations use interactive polkit authorization.
- **zenova-notifications:** notification display and history/Do Not Disturb integration.
- **zenova-workspaces:** workspace overview and switching using supported Wayland protocols.
- **zenova-settings-service:** versioned per-user preferences and migration, stored under the user's XDG config directory.

The first implementation may ship these as a single GTK application with separate windows/modules to reduce process overhead. Split processes only when lifecycle, crash isolation or resource measurements justify it.

## 3. Wayland integration

- Use GTK4 Layer Shell for panels, docks and desktop overlays.
- Use standard desktop-entry and XDG application conventions for application discovery and launching.
- Use layer-shell surfaces only for shell-owned surfaces; do not create fake window decorations that interfere with application input.
- Use supported Wayland protocols for workspaces and foreign toplevel/taskbar state. Waybar taskbar uses labwc's wlr-foreign-toplevel-management protocol. Debian Trixie ships Waybar 0.12, while Waybar documents ext-workspaces support from 0.14; Zenova therefore uses labwc keyboard workspace controls until a compatible panel build is selected.
- Keep labwc responsible for window placement, focus, keyboard shortcuts and window management.
- Preserve XWayland for compatible legacy applications.

## 4. Input behaviour

- Do not bind a left click on the desktop background to the root menu.
- Left click selects or activates the target control.
- Right click opens context menus only for the object under the pointer.
- Double-click opens desktop items when that preference is enabled.
- Dock single-click launches or focuses an application.
- Keyboard navigation and visible focus must work throughout the launcher and settings.
- Touchpad gestures are optional enhancements and must not be required for basic operation.

## 5. Appearance and motion

- Default theme: Midnight dark.
- Primary accent: electric violet; secondary highlight: sky blue; neutral silver text/surfaces.
- Use original Zenova icons, wallpaper, sound and boot/login artwork.
- Provide light mode, accent selection, reduced motion, high contrast and text scaling.
- Prefer compositor-supported effects and short transitions. Disable expensive blur/animation on low-memory or software-rendered hardware.
- Never depend on proprietary Apple assets or branding.

## 6. Preferences and update compatibility

Store user preferences in a versioned schema, for example `~/.config/zenova/settings.json`. Include schema version and validated defaults. Write atomically (temporary file, fsync where appropriate, rename); tolerate missing or malformed files by restoring safe defaults without deleting the user's original file.

System defaults belong under `/usr/share/zenova` or `/etc/zenova`; do not overwrite user configuration during package upgrades. Migrations must be explicit, tested and reversible where practical. Theme packages must not replace the official theme's files.

## 7. Resource and reliability requirements

- No shell component runs as root.
- Avoid polling when event-driven APIs are available.
- Coalesce status refreshes and avoid tight loops.
- Components must fail independently; a dock crash must not prevent the panel or compositor from starting.
- Log useful diagnostics without recording passwords, private file names or unnecessary personal data.
- Support a reduced-effects profile and a minimal fallback session.
- Measure cold boot, idle RAM, CPU use, application launch latency and behavior on 4 GB RAM hardware.

## 8. Delivery sequence

1. Add and validate GTK4 Layer Shell dependencies without changing the default session.
2. Implement a minimal Zenova panel and dock behind a selectable development session.
3. Add launcher and desktop-entry discovery.
4. Integrate settings schema and user preferences.
5. Implement Control Center quick controls, notifications and workspace UI.
6. Add first-run setup, login/lock artwork and boot animation.
7. Test pointer behaviour, keyboard accessibility, suspend/resume, display scaling and fallback rendering.
8. Make the custom shell the default only after Live Mode and installed-session validation.

## 9. Acceptance tests

- Left-click on empty desktop does not open a context menu.
- Right-click opens the appropriate context menu.
- Left-click on launcher/dock items performs the documented action.
- Panel and dock do not cover maximized application content unexpectedly.
- Launcher searches and launches installed desktop applications.
- Shell components restart independently after a crash.
- Preferences survive logout, reboot, package updates and supported schema migrations.
- Reduced-motion mode disables nonessential transitions.
- The shell remains usable on the 4 GB reference profile and with software rendering.
- The previous session remains selectable for recovery until the custom shell is release-qualified.

# Zenova Tahoe-inspired desktop implementation

This is an implementation backlog for bringing macOS-style workflows to Zenova
without copying Apple branding, proprietary assets, or platform code. Work is
delivered as compatible updates to existing Zenova packages and the OS image;
do not create duplicate applications where a package already exists.

## Baseline and repository ownership

- OS source: `Isaacog12/zenova-os`, current default branch `main`.
- Desktop applications and Store feed: `Isaacog12/zenova-store`, current
  default branch `main`.
- `Tifebot` is the CI/sync destination. Verify the exact commit and workflow
  result there before calling a change CI-verified.
- The OS repository's older documentation references `test-2-copy`, but that
  branch is not currently present in the repository's branch list. Do not
  force-push or silently recreate it. Reconcile stale branch documentation
  separately.
- Preserve package names, desktop IDs, user data locations, and upgrade paths.
  Existing apps are updated in place; no duplicate Store entries.

## Existing foundations found during source audit

| Area | Existing source/package | Remaining implementation |
|---|---|---|
| Control Center | Zenova GTK4 Control Center | Real quick-setting backends for network, Bluetooth, audio, brightness, power and Focus; clear unavailable/error states |
| Mission Control | GNOME Shell/Mutter overview and workspaces | Zenova keybindings, overview/workspace presentation and multi-monitor acceptance |
| Quick Look | Zenova Files plus Loupe/Evince/MPV | In-app Space preview for images, text, PDF and video with safe size/type limits |
| Widgets | Date/weather/battery cards in the Zenova Lock Screen app | Configurable desktop widget host, placement, persistence and provider permissions |
| Finder-style Files | Zenova Files with grid/list/column views | Gallery preview, tags/colours, metadata, better selection/context menus and preview |
| Lock screen | `zenova-lock-screen` Store package with a GNOME Shell extension and GTK4/Libadwaita settings app | Validate extension lifecycle, responsive layout, offline weather fallback and accessibility |
| Preview | Loupe and Evince packages | A unified Zenova Preview identity/interface only if it adds value beyond existing viewers |
| Screenshot | GNOME Screenshot and Wayland capture utilities | Zenova capture UI, annotation/crop, recording and clipboard/save destinations |
| Activity Monitor | GNOME System Monitor | Zenova-branded process/resource view only if required data/actions are missing |
| Passwords | GNOME Keyring foundation | A secure UI backed by Secret Service; never implement custom plaintext credential storage |
| Shortcuts | No confirmed Zenova workflow editor | Local, permission-scoped automation engine and visual editor |
| Voice Memos | PipeWire/GStreamer foundation | Local recording library, waveform, metadata and explicit microphone controls |

## Delivery phases

### Phase A — Desktop shell and interaction

1. Control Center: implement working controls through NetworkManager, BlueZ,
   PipeWire/WirePlumber, power-profiles-daemon and brightness interfaces where
   available. Controls must reflect real state and report unsupported hardware.
2. Mission Control: configure and test GNOME overview/workspace shortcuts,
   workspace thumbnails, window selection and multi-monitor behavior.
3. Lock screen: ship `zenova-lock-screen` as an independently installable Store
   package. Its package installs the GNOME Shell extension, enables it for active
   sessions and future logins, and removes its activation on uninstall. Retain
   GNOME's native unlock/authentication flow; test clock, notifications, battery
   and weather with network unavailable.
4. Desktop widgets: build a user-configurable host with persisted placement,
   resize/remove actions, accessibility and no unsolicited network access.

### Phase B — Files and document workflows

1. Extend Zenova Files rather than replacing its package or desktop ID.
2. Add Quick Look-style Space preview with safe previews for images, text,
   PDF and video; unsupported formats open in the user's configured app.
3. Add gallery view, metadata, tags/colour labels, bookmarks and polished
   context menus. Preserve original files and never move/delete without an
   explicit user action.
4. Integrate Preview with existing Loupe/Evince capabilities before deciding
   whether a separate package is warranted.

### Phase C — Productivity applications

1. Passwords: Secret Service/keyring integration, unlock confirmation, safe
   clipboard clearing, no telemetry and no custom cryptography.
2. Screenshot: Wayland-native capture, region/window/full-screen modes,
   annotation, screen recording, clipboard and file export.
3. Voice Memos: PipeWire/GStreamer recording, pause/resume, waveform,
   playback, rename and delete confirmation; recordings remain local.
4. Shortcuts: visual workflow editor, typed actions, explicit permissions,
   dry-run/confirmation for destructive actions and import/export.
5. Preview and Activity Monitor: reuse mature system libraries and APIs;
   provide Zenova-owned UI only where it improves integration over Loupe,
   Evince and GNOME System Monitor.

## Engineering and acceptance gates

- Debian 13 Trixie / GNOME 48 compatibility; no replacement of GNOME Shell,
  Mutter, GDM, Wayland, or the existing Zenova desktop architecture.
- GTK4/Libadwaita visual language, Inter typography, WhiteSur-compatible
  icons, Zenova-owned artwork and consistent window controls.
- Preserve desktop IDs, package names and user data. Store feed must contain
  exactly one entry per package and update existing installations in place.
- Every control must have a real backend; no decorative toggles or mock data.
- Add unit/static tests for backend parsing, error states, permissions and
  persistence. Run package build and Tifebot CI on the exact source commit.
- Runtime acceptance on a booted Debian 13 Zenova system is separate from CI.
  Record screenshots and test results; do not call a feature complete until
  keyboard, mouse, accessibility, offline and multi-monitor paths are checked.
- No installer or partitioning changes are part of this desktop project.

## Current status

Implementation update (2026-12-23): `zenova-lock-screen` 1.0.x has been added
as an installable Store package with an activation helper, GNOME autostart
registration and a GTK4/Libadwaita settings launcher. The OS image no longer
ships the extension files or enables the extension globally. Tifebot CI and
Store publication results are tracked against the exact Store commit; runtime
validation on a booted Zenova laptop is still outstanding. All other features
remain planned and are not claimed as implemented.

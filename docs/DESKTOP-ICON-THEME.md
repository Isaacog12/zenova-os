# Desktop icon theme and artwork

Zenova uses the pinned WhiteSur icon theme as its primary icon theme and WhiteSur cursors for pointer assets. Papirus is not installed or selected. The default WhiteSur colour variant is blue, which supplies the folder palette. GNOME dconf, GTK 3 and GTK 4 all select WhiteSur-dark; the icon theme inherits only Adwaita and hicolor as the secondary fallback chain.

The installer preserves WhiteSur's native application icons where they exist. If a shipped core app lacks a WhiteSur icon, the build creates a Zenova rounded-square gradient icon with a white vector pictogram and consistent shadow. It also supplies original Zenova Launchpad and Control Centre icons, empty/full Trash fallbacks, and missing symbolic Wi-Fi, battery, sound and quick-settings assets. The WhiteSur cursor theme is pinned to an immutable source commit.

Apple-specific product icon files and branded SVG metadata are removed during installation. The visible start-here artwork is replaced with original Zenova artwork. No Apple logo or trademark artwork is shipped.

## Audit and acceptance

- `scripts/install-whitesur-icons.sh` downloads the 2026-09-10 WhiteSur source archive and verifies its SHA-256 before installing it; it also checks out the pinned WhiteSur-cursors commit.
- `scripts/audit-icons.py` checks every `.desktop` entry in the ISO, confirms required app/status/trash/folder artwork and cursor assets, and writes a report of any Adwaita secondary fallback. Core Zenova apps are not allowed to fall back. Generic glyph icons and missing icons fail the audit.
- `scripts/audit-iso-icons.sh` extracts the actual built ISO and runs that audit against its installed files.
- `scripts/qemu-acceptance.sh` captures the dock, GNOME application grid (Launchpad) and Files sidebar in QEMU. It checks the app labels and screenshot pixel data. The workflow uploads these screenshots and the fallback report.

Any secondary fallback must be reviewed as a third-party application exception; it is recorded in the icon audit report rather than silently treated as a WhiteSur icon.

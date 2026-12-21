# Zenova Control Center implementation record

## Scope and evidence

The Control Center currently ships as a GTK4 Python application in both:
- `config/includes.chroot/usr/lib/zenova/`
- `updates/dock-performance/usr/lib/zenova/`

The two packaged copies must be byte-identical. The publish workflow enforces this with `cmp`.

The macOS-style multi-page Settings rebuild is in progress. A page is only described as working after it has a real backend and runtime evidence. Unsupported pages must say **Not available in this version**; no placeholder switches are permitted.

## Dock schema verification status

The repository contains Zenova dconf defaults for schema ID `org.gnome.shell.extensions.dash2dock-lite`, but it does not contain the Dash2Dock Lite extension source or its compiled schema. Therefore the repository alone cannot prove the complete key list or live-change behavior.

Before adding or changing any key, run on a booted Zenova system:

```bash
gsettings list-keys org.gnome.shell.extensions.dash2dock-lite
```

Also inspect the installed schema file:

```bash
sed -n '1,260p' /usr/share/gnome-shell/extensions/dash2dock-lite@icedman.github.com/schemas/org.gnome.shell.extensions.dash2dock-lite.gschema.xml
```

Record each key's exact type, range, default and description here before wiring a control. The current dconf defaults are configuration values, not proof that a key exists in the installed extension schema.

## Current known state (source inspection only)

- The existing Control Center uses GTK4 and a custom Dash2Dock Lite schema source.
- Its Dock page currently reads/writes `icon-size`, `animation-magnify`, `animation-bounce-height`, `icon-spacing`, `dock-padding`, `autohide-speed`, `animate-icons`, `animate-icons-unmute`, `open-app-animation`, `autohide-dash` and `trash-icon`.
- The current Dock page contains an `icon-size == 0` display workaround and tells users to log out and back in. These are known defects, not accepted behavior.
- The current source tree does not include the extension implementation, so position support, magnification direction, live changed-signal handling and indicator/recent-app behavior are not yet verified.
- No QEMU screenshot or live Dock acceptance result has been produced by this repository audit.

## Dash2Dock Lite runtime verification (2026-12-20)

The installed Zenova system was inspected directly. The extension schema exists at
`/usr/share/gnome-shell/extensions/dash2dock-lite@icedman.github.com/schemas/`.
The schema is not in the global GSettings search path, but it can be queried with
`gsettings --schemadir <schema-directory> ...`. The Control Center's
`Gio.SettingsSchemaSource.new_from_directory()` approach is therefore appropriate.

Confirmed installed schema ID:
`org.gnome.shell.extensions.dash2dock-lite`.

Confirmed key types and current values:
- `icon-size`: double, current 24.0; schema default 0.
- `animation-magnify`: double, current 0.05; schema default 0.30.
- `animation-bounce-height`: double, current 0.0; schema default 0.75.
- `dock-location`: integer, current 0; values from installed preferences UI: 0 Bottom, 1 Left, 2 Right, 3 Top.
- `autohide-speed`: double, current 0.05; schema default 0.5.
- Other confirmed keys include `animate-icons`, `animate-icons-unmute`,
  `open-app-animation`, `autohide-dash`, `icon-spacing`, `dock-padding`
  and `trash-icon`.

The installed extension source confirms a live settings callback:
`_enableSettings()` subscribes through `SettingsKeys.connectSettings()`, updates
the extension's in-memory setting, and queues the corresponding `REACTIONS`.
The reaction map includes:
- `dock-location`: layout, recreate_docks, animate_preview.
- `icon-size`: shrink, layout, animate_refresh.
- `animation-magnify`: layout, animate_preview.
- `animation-bounce-height`: animate_preview.
- `autohide-dash`: autohide.
- `icon-spacing`: icon_spacing, layout.
- `dock-padding`: layout, animate.

The installed preferences UI independently confirms live changed-signal listeners.
This establishes a source-backed live-update path; a full acceptance test on the
user's desktop is still required before calling the UI controls Working.

## Dock Settings implementation update (1.1.0 source)

- Added a Dock position dropdown wired to the verified integer mapping: Bottom=0,
  Left=1, Right=2, Top=3.
- Restore Defaults now also resets and refreshes the Dock position control.
- Removed the old icon-size zero-to-40 display substitution.
- Removed the obsolete logout/login warning from Dock slider feedback.
- Kept the installed extension schema as the source of truth; no speculative
  keys were introduced.
- The two Control Center source copies were updated identically.

The installed schema's `icon-size` default is still 0. A system-wide default
change to 48 px has not yet been implemented. Existing user value 24.0 is
preserved. Do not claim first-boot default behavior is corrected.

## Updater source correction (1.0.9)

- The release API and asset prefix now target `Isaacog12/zenova-os`, matching the repository that publishes the release.
- Debian version ordering, bounded release metadata retrieval and SHA-256 verification are factored into a GTK-independent helper module and covered by unit tests.
- The package version is defined once in `updates/dock-performance/DEBIAN/control`; the package README points to that file rather than duplicating a version string.
- The release workflow checks source/package parity for the helper and runs the focused updater tests.

These are source changes. They are not evidence of a successful Debian package install, release download, QEMU boot or live desktop behavior.

## Runtime evidence log

Add dated command output, test logs and QEMU screenshots here. Do not mark a page or setting Working without an executed test on the target environment.


## macOS-style Settings sidebar update (1.2.0)

- Reordered the sidebar to place Search first and a Google Account entry immediately below it.
- Added the macOS-style category names and grouping: Connectivity, System, Notifications & Focus, Security, Hardware and Zenova.
- Added symbolic category icons, compact navigation rows, a selected-row treatment, a centered page title and back/forward navigation history.
- Added search filtering across page names and keywords.
- Added a Google Account landing page that delegates sign-in to GNOME Online Accounts. The sidebar currently shows a generic account icon and sign-in/manage prompt; live Google profile name, email, avatar and service toggles are not implemented in this release.
- Existing Dock controls are now presented under **Desktop & Dock**. Pages backed by GNOME Control Center launch the corresponding system panel. Features without a native backend display **Not available in this version** rather than fake controls.
- The source and packaged Control Center files are kept byte-identical.

This is a source/package update only. It has not yet been built, installed or visually verified on the laptop. The 1.2.0 package must pass CI and then be installed through Zenova Update Manager before runtime acceptance testing.

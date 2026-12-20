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

## Updater source correction (1.0.9)

- The release API and asset prefix now target `Isaacog12/zenova-os`, matching the repository that publishes the release.
- Debian version ordering, bounded release metadata retrieval and SHA-256 verification are factored into a GTK-independent helper module and covered by unit tests.
- The package version is defined once in `updates/dock-performance/DEBIAN/control`; the package README points to that file rather than duplicating a version string.
- The release workflow checks source/package parity for the helper and runs the focused updater tests.

These are source changes. They are not evidence of a successful Debian package install, release download, QEMU boot or live desktop behavior.

## Runtime evidence log

Add dated command output, test logs and QEMU screenshots here. Do not mark a page or setting Working without an executed test on the target environment.

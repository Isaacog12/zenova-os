#!/usr/bin/python3
"""Zenova Control Center: lightweight GTK4 settings and system overview."""
from __future__ import annotations
import os
import platform
import shutil
import subprocess
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, Gtk

from settings import apply_gtk_preferences, load_settings, save_settings, theme_css


CSS = b"""
window { background: #0b1020; color: #e8edff; }
headerbar { background: #101629; color: #edf1ff; border-bottom: 1px solid #283453; }
.navigation { background: #101629; padding: 14px; }
.nav-title { color: #a9a7ff; font-size: 19px; font-weight: 700; padding: 12px 8px 20px; }
.nav-button { color: #dce4ff; background: transparent; border-radius: 8px; padding: 10px; }
.nav-button:hover, .nav-button:checked { background: #29345a; }
.content { padding: 16px; }
.page-title { font-size: 25px; font-weight: 700; color: #ffffff; }
.muted { color: #aab6d5; }
.panel { background: #141e35; border: 1px solid #293653; border-radius: 13px; padding: 17px; }
.metric { font-size: 21px; font-weight: 700; color: #ffffff; }
.action { background: #303d70; color: #ffffff; border-radius: 9px; padding: 10px 14px; }
"""


def read_mem_gib() -> str:
    try:
        values = {}
        for line in Path("/proc/meminfo").read_text().splitlines():
            key, value = line.split(":", 1)
            values[key] = int(value.strip().split()[0])
        total = values["MemTotal"] / 1024 / 1024
        available = values.get("MemAvailable", values["MemFree"]) / 1024 / 1024
        return f"{available:.1f} / {total:.1f} GiB available"
    except (OSError, KeyError, ValueError):
        return "Unavailable"


def os_name() -> str:
    try:
        for line in Path("/etc/os-release").read_text().splitlines():
            if line.startswith("PRETTY_NAME="):
                return line.split("=", 1)[1].strip().strip('"')
    except OSError:
        pass
    return "Zenova development image"


def service_state(service: str) -> str:
    try:
        result = subprocess.run(
            ["systemctl", "is-active", service],
            capture_output=True, text=True, timeout=3, check=False,
        )
        return result.stdout.strip() or "unknown"
    except (OSError, subprocess.TimeoutExpired):
        return "unknown"


def launch(command: list[str]) -> None:
    try:
        subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    except OSError:
        pass


class ControlCenter(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="name.zenova.ControlCenter")
        self.window = None
        self.stack = None

    def do_activate(self):
        if self.window:
            self.window.present()
            return
        display = Gdk.Display.get_default()
        provider = Gtk.CssProvider()
        preferences = load_settings()
        apply_gtk_preferences(preferences)
        provider.load_from_data(CSS)
        if display:
            Gtk.StyleContext.add_provider_for_display(display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
            theme_provider = Gtk.CssProvider()
            theme_provider.load_from_data(theme_css(preferences))
            Gtk.StyleContext.add_provider_for_display(display, theme_provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1)

        self.window = Gtk.ApplicationWindow(application=self, title="Zenova Control Center")
        self.window.set_default_size(900, 640)
        self.window.set_size_request(560, 460)
        shell = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        nav = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=7)
        nav.add_css_class("navigation")
        nav.set_size_request(168, -1)
        brand = Gtk.Label(label="◆  ZENOVA")
        brand.add_css_class("nav-title")
        brand.set_xalign(0)
        nav.append(brand)
        self.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.NONE if load_settings().get("appearance", {}).get("reduced_motion", False) else Gtk.StackTransitionType.CROSSFADE)
        self.stack.set_hexpand(True)
        self.stack.set_vexpand(True)
        pages = [
            ("overview", "Overview", self.overview_page()),
            ("appearance", "Appearance", self.appearance_page()),
            ("personalization", "Dock & Preferences", self.preferences_page()),
            ("notifications", "Notifications", self.notifications_page()),
            ("hardware", "Hardware", self.hardware_page()),
            ("security", "Security", self.security_page()),
            ("about", "About Zenova", self.about_page()),
        ]
        for name, title, page in pages:
            self.stack.add_named(page, name)
            button = Gtk.ToggleButton(label=title)
            button.add_css_class("nav-button")
            button.set_active(name == "overview")
            button.connect("toggled", self.on_nav, name)
            nav.append(button)
        nav.append(Gtk.Box(vexpand=True))
        version = Gtk.Label(label="A New Era of Computing")
        version.add_css_class("muted")
        nav.append(version)
        shell.append(nav)
        content_scroll = Gtk.ScrolledWindow()
        content_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        content_scroll.set_hexpand(True)
        content_scroll.set_vexpand(True)
        content_scroll.set_child(self.stack)
        shell.append(content_scroll)
        self.window.set_child(shell)
        self.window.present()

    def on_nav(self, button, name):
        if button.get_active():
            self.stack.set_visible_child_name(name)
            parent = button.get_parent()
            for child in parent:
                if isinstance(child, Gtk.ToggleButton) and child is not button:
                    child.set_active(False)

    def page(self, title: str, subtitle: str = ""):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        box.add_css_class("content")
        heading = Gtk.Label(label=title)
        heading.add_css_class("page-title")
        heading.set_xalign(0)
        box.append(heading)
        if subtitle:
            sub = Gtk.Label(label=subtitle)
            sub.add_css_class("muted")
            sub.set_xalign(0)
            sub.set_wrap(True)
            box.append(sub)
        return box

    def card(self, heading: str, detail: str):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=7)
        box.add_css_class("panel")
        title = Gtk.Label(label=heading)
        title.set_xalign(0)
        title.add_css_class("muted")
        value = Gtk.Label(label=detail)
        value.set_xalign(0)
        value.set_wrap(True)
        value.add_css_class("metric")
        box.append(title)
        box.append(value)
        return box

    def action_button(self, label: str, command: list[str]):
        button = Gtk.Button(label=label)
        button.add_css_class("action")
        button.set_halign(Gtk.Align.START)
        button.connect("clicked", lambda _button: launch(command))
        return button

    def overview_page(self):
        box = self.page("Welcome to Zenova", "Your computer, your workspace. This development build is designed around a lightweight Wayland desktop.")
        grid = Gtk.FlowBox()
        grid.set_selection_mode(Gtk.SelectionMode.NONE)
        grid.set_min_children_per_line(1)
        grid.set_max_children_per_line(2)
        grid.set_row_spacing(12)
        grid.set_column_spacing(12)
        grid.set_homogeneous(True)
        for item in [
            self.card("Operating system", os_name()),
            self.card("Desktop session", os.environ.get("XDG_CURRENT_DESKTOP", "labwc / Wayland")),
            self.card("Memory", read_mem_gib()),
            self.card("Architecture", platform.machine()),
        ]:
            grid.append(item)
        box.append(grid)
        label = Gtk.Label(label="Quick actions")
        label.set_xalign(0)
        label.add_css_class("page-title")
        box.append(label)
        actions = Gtk.FlowBox()
        actions.set_selection_mode(Gtk.SelectionMode.NONE)
        actions.set_column_spacing(10)
        actions.set_row_spacing(10)
        for text, command in [
            ("Software center", ["gnome-software"]),
            ("Open files", ["thunar"]),
            ("Text editor", ["mousepad"]),
            ("Video player", ["mpv"]),
            ("PDF viewer", ["atril"]),
            ("Open terminal", ["foot"]),
            ("Open browser", ["firefox-esr"]),
            ("Display settings", ["wdisplays"]),
            ("Sound settings", ["pavucontrol"]),
            ("Network settings", ["nm-connection-editor"]),
            ("Bluetooth", ["blueman-manager"]),
            ("Lock screen", ["python3", "/usr/lib/zenova/lock_screen.py"]),
        ]:
            actions.append(self.action_button(text, command))
        box.append(actions)
        return box

    def info_page(self, title, description, rows):
        box = self.page(title, description)
        for key, value in rows:
            box.append(self.card(key, value))
        return box

    def preferences_page(self):
        settings = load_settings()
        dock = settings.get("dock", {})
        box = self.page(
            "Dock & Preferences",
            "Choose how the Zenova dock behaves. Changes are saved to your user profile and take effect the next time the dock starts."
        )

        position_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        position_label = Gtk.Label(label="Dock position")
        position_label.set_xalign(0)
        position_label.set_hexpand(True)
        position_row.append(position_label)
        position_select = Gtk.DropDown.new_from_strings(["Bottom", "Left", "Right"])
        position_select.set_selected({"bottom": 0, "left": 1, "right": 2}.get(dock.get("position", "bottom"), 0))
        position_row.append(position_select)
        position_row.add_css_class("panel")
        box.append(position_row)

        size_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        size_label = Gtk.Label(label="Dock icon size")
        size_label.set_xalign(0)
        size_label.set_hexpand(True)
        size_row.append(size_label)
        size_select = Gtk.DropDown.new_from_strings(["Small", "Default", "Large"])
        size_select.set_selected({36: 0, 42: 1, 48: 2}.get(dock.get("icon_size", 42), 1))
        size_row.append(size_select)
        size_row.add_css_class("panel")
        box.append(size_row)

        magnification = Gtk.CheckButton(label="Enable pointer magnification")
        magnification.set_active(dock.get("magnification", True))
        magnification.add_css_class("panel")
        box.append(magnification)
        auto_hide = Gtk.CheckButton(label="Automatically hide the dock")
        auto_hide.set_active(dock.get("auto_hide", False))
        auto_hide.add_css_class("panel")
        box.append(auto_hide)

        status = Gtk.Label(label="")
        status.add_css_class("muted")
        status.set_xalign(0)
        save = Gtk.Button(label="Save preferences")
        save.add_css_class("action")
        save.set_halign(Gtk.Align.START)

        def save_preferences(_button):
            position = ["bottom", "left", "right"][position_select.get_selected()]
            icon_size = [36, 42, 48][size_select.get_selected()]
            try:
                save_settings({
                    "dock": {
                        "position": position,
                        "icon_size": icon_size,
                        "magnification": magnification.get_active(),
                        "auto_hide": auto_hide.get_active()
                    }
                })
                status.set_text("Saved. Restart the dock or sign out and back in to apply.")
            except (OSError, ValueError) as error:
                status.set_text(f"Could not save preferences: {error}")

        save.connect("clicked", save_preferences)
        box.append(save)
        box.append(status)
        return box

    def appearance_page(self):
        current = load_settings().get("appearance", {})
        desktop_wallpapers = [
            ("Aurora Flow", "/usr/share/backgrounds/zenova/01-aurora-flow.svg"),
            ("Alpine Dusk", "/usr/share/backgrounds/zenova/02-alpine-dusk.svg"),
            ("Liquid Glass", "/usr/share/backgrounds/zenova/03-liquid-glass.svg"),
            ("Cosmic Horizon", "/usr/share/backgrounds/zenova/04-cosmic-horizon.svg"),
            ("Pacific Evening", "/usr/share/backgrounds/zenova/05-pacific-evening.svg"),
        ]
        lock_wallpapers = [
            ("Starry Dunes", "/usr/share/backgrounds/zenova/lock/01-starry-dunes.svg"),
            ("Misty Lake", "/usr/share/backgrounds/zenova/lock/02-misty-lake.svg"),
        ]
        selected_paths = {
            "wallpaper": current.get("wallpaper", desktop_wallpapers[0][1]),
            "lock_wallpaper": current.get("lock_wallpaper", lock_wallpapers[0][1]),
        }
        box = self.page(
            "Appearance",
            "Choose a desktop background and a separate lock-screen image. Your choices stay saved in your user profile."
        )

        def add_gallery(title, items, setting_key, preview_height):
            heading = Gtk.Label(label=title)
            heading.set_xalign(0)
            heading.add_css_class("page-title")
            box.append(heading)
            preview = Gtk.Picture.new_for_filename(selected_paths[setting_key])
            preview.set_size_request(500, preview_height)
            preview.set_can_shrink(True)
            preview.set_halign(Gtk.Align.FILL)
            box.append(preview)
            names = [item[0] for item in items]
            dropdown = Gtk.DropDown.new_from_strings(names)
            selected_index = next((i for i, item in enumerate(items) if item[1] == selected_paths[setting_key]), 0)
            dropdown.set_selected(selected_index)
            dropdown.add_css_class("panel")
            def changed(widget, _pspec):
                index = widget.get_selected()
                if index < len(items):
                    selected_paths[setting_key] = items[index][1]
                    preview.set_filename(selected_paths[setting_key])
            dropdown.connect("notify::selected", changed)
            box.append(dropdown)
            custom = Gtk.Button(label="Choose a custom image…")
            custom.set_halign(Gtk.Align.START)
            status = Gtk.Label(label=selected_paths[setting_key])
            status.set_xalign(0)
            status.set_wrap(True)
            status.add_css_class("muted")
            custom.connect("clicked", self.choose_wallpaper, status, setting_key, preview, selected_paths)
            box.append(custom)
            box.append(status)
            return status

        add_gallery("Desktop backgrounds", desktop_wallpapers, "wallpaper", 220)
        add_gallery("Lock-screen images", lock_wallpapers, "lock_wallpaper", 180)

        theme_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        theme_label = Gtk.Label(label="Color mode"); theme_label.set_xalign(0); theme_label.set_hexpand(True)
        theme_row.append(theme_label)
        theme = Gtk.DropDown.new_from_strings(["Dark", "Light", "System"])
        theme.set_selected({"dark": 0, "light": 1, "system": 2}.get(current.get("theme", "dark"), 0))
        theme_row.append(theme); theme_row.add_css_class("panel"); box.append(theme_row)
        accent_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        accent_label = Gtk.Label(label="Accent colour"); accent_label.set_xalign(0); accent_label.set_hexpand(True)
        accent_row.append(accent_label)
        accent = Gtk.DropDown.new_from_strings(["Violet", "Blue", "Teal", "Rose", "Amber"])
        accent.set_selected({"violet": 0, "blue": 1, "teal": 2, "rose": 3, "amber": 4}.get(current.get("accent", "violet"), 0))
        accent_row.append(accent); accent_row.add_css_class("panel"); box.append(accent_row)
        reduced = Gtk.CheckButton(label="Reduce motion and transitions")
        reduced.set_active(current.get("reduced_motion", False)); reduced.add_css_class("panel"); box.append(reduced)
        high_contrast = Gtk.CheckButton(label="High contrast accessibility")
        high_contrast.set_active(current.get("high_contrast", False)); high_contrast.add_css_class("panel"); box.append(high_contrast)
        scale_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        scale_label = Gtk.Label(label="Text size"); scale_label.set_xalign(0); scale_label.set_hexpand(True)
        scale_row.append(scale_label)
        scale_values = [80, 90, 100, 110, 125, 150]
        scale = Gtk.DropDown.new_from_strings([f"{value}%" for value in scale_values])
        scale.set_selected(scale_values.index(current.get("text_scale", 100)) if current.get("text_scale", 100) in scale_values else 2)
        scale_row.append(scale); scale_row.add_css_class("panel"); box.append(scale_row)
        status = Gtk.Label(label="Changes are saved to your user profile. Lock-screen images are used when you lock the session.")
        status.set_xalign(0); status.set_wrap(True); status.add_css_class("muted")
        save = Gtk.Button(label="Save appearance"); save.add_css_class("action"); save.set_halign(Gtk.Align.START)
        def save_appearance(_button):
            values = {"appearance": {
                "theme": ["dark", "light", "system"][theme.get_selected()],
                "accent": ["violet", "blue", "teal", "rose", "amber"][accent.get_selected()],
                "reduced_motion": reduced.get_active(),
                "high_contrast": high_contrast.get_active(),
                "text_scale": scale_values[scale.get_selected()],
                "wallpaper": selected_paths["wallpaper"],
                "lock_wallpaper": selected_paths["lock_wallpaper"],
            }}
            try:
                save_settings(values)
                apply_gtk_preferences(load_settings())
                selected_theme = values["appearance"]["theme"]
                if selected_theme in {"dark", "light"} and shutil.which("gsettings"):
                    scheme = "prefer-dark" if selected_theme == "dark" else "prefer-light"
                    subprocess.run(["gsettings", "set", "org.gnome.desktop.interface", "color-scheme", scheme],
                                   capture_output=True, check=False)
                if shutil.which("gsettings"):
                    factor = str(values["appearance"]["text_scale"] / 100)
                    subprocess.run(["gsettings", "set", "org.gnome.desktop.interface", "text-scaling-factor", factor],
                                   capture_output=True, check=False)
                if shutil.which("swaybg"):
                    subprocess.run(["pkill", "-x", "swaybg"], capture_output=True, check=False)
                    subprocess.Popen(["swaybg", "-i", selected_paths["wallpaper"], "-m", "fill"],
                                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL, start_new_session=True)
                status.set_text("Saved. Your desktop background is applied now; the selected lock-screen image is used the next time you lock.")
            except (OSError, ValueError) as error:
                status.set_text(f"Could not save appearance: {error}")
        save.connect("clicked", save_appearance)
        box.append(save); box.append(status)
        lock_now = Gtk.Button(label="Preview lock screen (lock this session)")
        lock_now.set_halign(Gtk.Align.START)
        lock_now.connect("clicked", lambda *_: launch(["python3", "/usr/lib/zenova/lock_screen.py"]))
        box.append(lock_now)
        return box

    def choose_wallpaper(self, _button, status, setting_key, preview, selected_paths):
        chooser = Gtk.FileChooserNative.new(
            "Choose an image", self.window,
            Gtk.FileChooserAction.OPEN, "Choose", "Cancel",
        )
        image_filter = Gtk.FileFilter()
        image_filter.set_name("Images")
        for pattern in ("*.png", "*.jpg", "*.jpeg", "*.webp", "*.svg"):
            image_filter.add_pattern(pattern)
        chooser.add_filter(image_filter)
        def selected(dialog, response):
            if response == Gtk.ResponseType.ACCEPT:
                file = dialog.get_file()
                path = file.get_path() if file else None
                if path:
                    selected_paths[setting_key] = path
                    preview.set_filename(path)
                    status.set_text(path)
            dialog.destroy()
        chooser.connect("response", selected)
        chooser.show()

    def notifications_page(self):
        box = self.page("Notification Centre", "Review recent alerts, restore dismissed notifications and control Do Not Disturb. Mako keeps a rolling notification history.")
        box.append(self.card("Notification daemon", "mako available" if shutil.which("mako") else "not installed"))
        status = Gtk.Label(label="Notification history has not been loaded yet.")
        status.set_xalign(0); status.set_wrap(True); status.add_css_class("muted")
        history_view = Gtk.TextView()
        history_view.set_editable(False)
        history_view.set_cursor_visible(False)
        history_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        history_view.add_css_class("panel")
        history_scroll = Gtk.ScrolledWindow()
        history_scroll.set_min_content_height(220)
        history_scroll.set_child(history_view)
        def load_history(*_args):
            if not shutil.which("makoctl"):
                status.set_text("makoctl is not installed in this session.")
                return
            try:
                result = subprocess.run(["makoctl", "history"], capture_output=True, text=True, timeout=5, check=False)
                text = result.stdout.strip() if result.returncode == 0 else (result.stderr.strip() or "Could not read notification history.")
                history_view.get_buffer().set_text(text or "No dismissed notifications in history.")
                status.set_text("Notification history refreshed.")
            except (OSError, subprocess.TimeoutExpired) as error:
                status.set_text(f"Could not read notification history: {error}")
        def run_mako(args, message):
            if not shutil.which("makoctl"):
                status.set_text("makoctl is not installed in this session.")
                return
            try:
                result = subprocess.run(["makoctl", *args], capture_output=True, text=True, timeout=5, check=False)
                status.set_text(message if result.returncode == 0 else (result.stderr.strip() or "Notification command failed."))
                load_history()
            except (OSError, subprocess.TimeoutExpired) as error:
                status.set_text(f"Could not update notifications: {error}")
        refresh = Gtk.Button(label="Refresh history"); refresh.set_halign(Gtk.Align.START)
        refresh.connect("clicked", load_history)
        restore = Gtk.Button(label="Restore most recent"); restore.add_css_class("action"); restore.set_halign(Gtk.Align.START)
        restore.connect("clicked", lambda *_: run_mako(["restore"], "Most recent notification restored."))
        enable = Gtk.Button(label="Turn on Do Not Disturb"); enable.set_halign(Gtk.Align.START)
        enable.connect("clicked", lambda *_: run_mako(["mode", "-a", "do-not-disturb"], "Do Not Disturb enabled."))
        disable = Gtk.Button(label="Turn off Do Not Disturb"); disable.set_halign(Gtk.Align.START)
        disable.connect("clicked", lambda *_: run_mako(["mode", "-r", "do-not-disturb"], "Do Not Disturb disabled."))
        clear = Gtk.Button(label="Dismiss visible notifications"); clear.set_halign(Gtk.Align.START)
        clear.connect("clicked", lambda *_: run_mako(["dismiss", "-a"], "Visible notifications dismissed."))
        box.append(history_scroll)
        box.append(refresh); box.append(restore); box.append(enable); box.append(disable); box.append(clear)
        box.append(status)
        load_history()
        return box

    def hardware_page(self):
        return self.info_page("Hardware", "Detected runtime information. Driver and device diagnostics will be expanded in later releases.", [
            ("Processor", platform.processor() or "Not reported"),
            ("Machine", platform.machine()),
            ("Kernel", platform.release()),
            ("Memory", read_mem_gib()),
            ("Root filesystem free space", f"{shutil.disk_usage('/').free / 1024**3:.1f} GiB"),
        ])

    def security_page(self):
        apparmor = service_state("apparmor.service")
        firewall = service_state("firewalld.service")
        box = self.page("Security", "Zenova's development image includes AppArmor and firewalld. Verify these states on the installed system.")
        grid = Gtk.FlowBox()
        grid.set_selection_mode(Gtk.SelectionMode.NONE)
        grid.set_min_children_per_line(1)
        grid.set_max_children_per_line(2)
        grid.set_row_spacing(12)
        grid.set_column_spacing(12)
        grid.set_homogeneous(True)
        grid.append(self.card("AppArmor service", apparmor))
        grid.append(self.card("Firewall service", firewall))
        box.append(grid)
        note = Gtk.Label(label="This panel reports service state; it does not change firewall rules or security policy.")
        note.add_css_class("muted")
        note.set_wrap(True)
        note.set_xalign(0)
        box.append(note)
        return box

    def about_page(self):
        return self.info_page("About Zenova", "Zenova OS — A New Era of Computing.", [
            ("Release channel", "Development / pre-alpha"),
            ("Base system", "Debian 13 (Trixie)"),
            ("Desktop foundation", "labwc, Wayland and Waybar"),
            ("Project", "https://github.com/Isaacog12/zenova-os"),
        ])


if __name__ == "__main__":
    raise SystemExit(ControlCenter().run())

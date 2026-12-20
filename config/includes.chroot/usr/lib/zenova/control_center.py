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
from gi.repository import Gdk, Gio, Gtk


CSS = b"""
window { background: #f5f5f7; color: #1d1d1f; }
.navigation { background: #f2f2f4; padding: 22px 14px 16px; border-right: 1px solid #dedee3; }
.nav-title { color: #1d1d1f; font-size: 22px; font-weight: 800; padding: 10px 12px 3px; letter-spacing: .5px; }
.nav-subtitle { color: #77777d; font-size: 10px; font-weight: 700; letter-spacing: 1.4px; padding: 0 12px 18px; }
.nav-section { color: #8a8a90; font-size: 10px; font-weight: 800; letter-spacing: 1px; padding: 14px 12px 5px; }
.nav-button { color: #333338; background: transparent; border: 1px solid transparent; border-radius: 8px; padding: 9px 12px; min-height: 38px; font-weight: 550; }
.nav-button:hover { color: #111114; background: #e6e6ea; }
.nav-button:checked { color: #ffffff; background: #0878e8; border: 1px solid #0878e8; }
.sidebar-footer { color: #88888e; font-size: 10px; padding: 12px; }
.main-area { background: #ffffff; }
.topbar { background: #ffffff; border-bottom: 1px solid #e7e7eb; padding: 16px 30px; }
.topbar-title { color: #202024; font-size: 12px; font-weight: 750; letter-spacing: 1px; }
.topbar-hint { color: #85858b; font-size: 11px; }
.content { padding: 30px 34px; }
.page-title { font-size: 29px; font-weight: 750; color: #1d1d1f; }
.page-subtitle { color: #6e6e73; font-size: 13px; }
.muted { color: #6e6e73; }
.panel { background: #f5f5f7; border: 1px solid #e5e5e9; border-radius: 13px; padding: 19px; }
.metric { font-size: 18px; font-weight: 650; color: #242428; }
.action { background: #0878e8; color: #ffffff; border: 1px solid #0878e8; border-radius: 9px; padding: 9px 15px; font-weight: 600; }
.action:hover { background: #0068d7; }
.card-label { color: #77777d; font-size: 10px; font-weight: 750; letter-spacing: .8px; }
section, .content separator { color: #e5e5e9; }
scale trough { background: #dedee3; border-radius: 99px; min-height: 6px; }
scale highlight { background: #0878e8; border-radius: 99px; }
scale slider { background: #ffffff; border: 2px solid #0878e8; min-width: 16px; min-height: 16px; }
switch:checked { background: #0878e8; }
entry, searchentry { background: #e9e9ed; color: #222226; border: 1px solid #dedee3; border-radius: 8px; }
scrolledwindow { background: transparent; }
""";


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
        provider.load_from_data(CSS)
        if display:
            Gtk.StyleContext.add_provider_for_display(display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        self.window = Gtk.ApplicationWindow(application=self, title="Zenova Settings")
        self.window.set_default_size(1120, 760)
        self.window.set_size_request(760, 560)
        shell = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)

        nav = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
        nav.add_css_class("navigation")
        nav.set_size_request(226, -1)
        brand = Gtk.Label(label="ZENOVA")
        brand.add_css_class("nav-title")
        brand.set_xalign(0)
        nav.append(brand)
        brand_sub = Gtk.Label(label="CONTROL CENTRE")
        brand_sub.add_css_class("nav-subtitle")
        brand_sub.set_xalign(0)
        nav.append(brand_sub)
        self.nav_search = Gtk.SearchEntry()
        self.nav_search.set_placeholder_text("Search Settings")
        self.nav_search.connect("search-changed", self.filter_navigation)
        nav.append(self.nav_search)

        section = Gtk.Label(label="PERSONALIZATION")
        section.add_css_class("nav-section")
        section.set_xalign(0)
        nav.append(section)

        self.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE)
        self.stack.set_transition_duration(160)
        self.stack.set_hexpand(True)
        self.stack.set_vexpand(True)
        pages = [
            ("overview", "Overview", self.overview_page()),
            ("appearance", "Appearance", self.appearance_page()),
            ("dock", "Dock", self.dock_page()),
            ("network", "Network", self.network_page()),
            ("software", "Software Update", self.software_page()),
            ("hardware", "Hardware", self.hardware_page()),
            ("security", "Security", self.security_page()),
            ("about", "About Zenova", self.about_page()),
        ]
        self.nav_buttons = {}
        for index, (name, title, page) in enumerate(pages):
            if name in ("network", "software", "hardware"):
                section = Gtk.Label(label="SYSTEM")
                section.add_css_class("nav-section")
                section.set_xalign(0)
                nav.append(section)
            if name == "about":
                section = Gtk.Label(label="INFORMATION")
                section.add_css_class("nav-section")
                section.set_xalign(0)
                nav.append(section)
            scroller = Gtk.ScrolledWindow()
            scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            scroller.set_child(page)
            self.stack.add_named(scroller, name)
            button = Gtk.ToggleButton(label=title)
            button.add_css_class("nav-button")
            button.set_halign(Gtk.Align.FILL)
            button.set_active(name == "overview")
            button.connect("toggled", self.on_nav, name)
            self.nav_buttons[name] = button
            nav.append(button)

        nav.append(Gtk.Box(vexpand=True))
        footer = Gtk.Label(label="A NEW ERA OF COMPUTING")
        footer.add_css_class("sidebar-footer")
        footer.set_xalign(0)
        nav.append(footer)

        main = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        main.add_css_class("main-area")
        main.set_hexpand(True)
        topbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        topbar.add_css_class("topbar")
        top_label = Gtk.Label(label="SYSTEM SETTINGS")
        top_label.add_css_class("topbar-title")
        top_label.set_xalign(0)
        topbar.append(top_label)
        topbar.append(Gtk.Box(hexpand=True))
        hint = Gtk.Label(label="Configure your Zenova experience")
        hint.add_css_class("topbar-hint")
        topbar.append(hint)
        main.append(topbar)
        main.append(self.stack)

        shell.append(nav)
        shell.append(main)
        self.window.set_child(shell)
        self.window.present()

    def on_nav(self, button, name):
        if button.get_active():
            self.stack.set_visible_child_name(name)
            for other_name, other_button in self.nav_buttons.items():
                if other_name != name and other_button.get_active():
                    other_button.set_active(False)

    def filter_navigation(self, entry):
        query = entry.get_text().strip().lower()
        for name, button in self.nav_buttons.items():
            button.set_visible(not query or query in name.lower() or query in button.get_label().lower())

    def network_page(self):
        box = self.page("Network", "Manage Wi-Fi, wired connections, VPN and network devices.")
        box.append(self.card("Network settings", "Open the system network panel to connect to Wi-Fi, configure wired networking and manage VPN connections."))
        box.append(self.action_button("Open Network Settings", ["gnome-control-center", "wifi"]))
        return box

    def software_page(self):
        box = self.page("Software Update", "Keep Zenova, its desktop components and installed applications secure and up to date.")
        box.append(self.card("Zenova Update Manager", "Check configured software repositories, review available updates, read package descriptions and changelogs, and select exactly which updates to install."))
        box.append(self.action_button("Open Software Update", ["/usr/bin/python3", "/usr/lib/zenova/update_manager.py"]))
        return box

    def page(self, title: str, subtitle: str = ""):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        box.add_css_class("content")
        heading = Gtk.Label(label=title)
        heading.add_css_class("page-title")
        heading.set_xalign(0)
        box.append(heading)
        if subtitle:
            sub = Gtk.Label(label=subtitle)
            sub.add_css_class("page-subtitle")
            sub.set_xalign(0)
            sub.set_wrap(True)
            sub.set_max_width_chars(100)
            box.append(sub)
        return box

    def card(self, heading: str, detail: str):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=7)
        box.add_css_class("panel")
        title = Gtk.Label(label=heading.upper())
        title.set_xalign(0)
        title.add_css_class("card-label")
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
        button.set_tooltip_text(label)
        button.set_halign(Gtk.Align.START)
        button.connect("clicked", lambda _button: launch(command))
        return button

    def overview_page(self):
        box = self.page("Welcome to Zenova", "Your computer, your workspace. This development build is designed around a lightweight Wayland desktop.")
        grid = Gtk.Grid(column_spacing=12, row_spacing=12)
        grid.attach(self.card("Operating system", os_name()), 0, 0, 1, 1)
        grid.attach(self.card("Desktop session", os.environ.get("XDG_CURRENT_DESKTOP", "GNOME / Wayland")), 1, 0, 1, 1)
        grid.attach(self.card("Memory", read_mem_gib()), 0, 1, 1, 1)
        grid.attach(self.card("Architecture", platform.machine()), 1, 1, 1, 1)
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
            ("Open files", ["nautilus"]),
            ("Text editor", ["gnome-text-editor"]),
            ("Video player", ["mpv"]),
            ("PDF viewer", ["evince"]),
            ("Open terminal", ["gnome-terminal"]),
            ("Open browser", ["firefox-esr"]),
            ("Display settings", ["gnome-control-center", "display"]),
            ("Sound settings", ["pavucontrol"]),
            ("Network settings", ["gnome-control-center", "wifi"]),
            ("Bluetooth", ["gnome-control-center", "bluetooth"]),
        ]:
            actions.append(self.action_button(text, command))
        box.append(actions)
        return box

    def info_page(self, title, description, rows):
        box = self.page(title, description)
        for key, value in rows:
            box.append(self.card(key, value))
        return box

    def appearance_page(self):
        box = self.page(
            "Appearance",
            "Choose a Zenova wallpaper. Automatic mode follows the local time: dawn, daytime, sunset and night.",
        )
        box.append(self.card("Desktop style", "Zenova dark glass theme with a floating application dock"))
        title = Gtk.Label(label="Wallpaper")
        title.set_xalign(0)
        title.add_css_class("page-title")
        box.append(title)
        choices = Gtk.FlowBox()
        choices.set_selection_mode(Gtk.SelectionMode.NONE)
        choices.set_column_spacing(10)
        choices.set_row_spacing(10)
        for label, mode in [
            ("Automatic day / night", "auto"),
            ("Dawn", "dawn"),
            ("Day", "day"),
            ("Sunset", "dusk"),
            ("Night", "night"),
        ]:
            button = Gtk.Button(label=label)
            button.add_css_class("action")
            button.connect(
                "clicked",
                lambda _button, selected=mode: launch(
                    ["/usr/local/bin/zenova-wallpaper", "--set", selected]
                ),
            )
            choices.append(button)
        box.append(choices)
        note = Gtk.Label(
            label="Wallpaper selection is stored in your user settings. Automatic mode updates as the local time changes."
        )
        note.add_css_class("muted")
        note.set_wrap(True)
        note.set_xalign(0)
        box.append(note)
        return box

    def dock_page(self):
        """Live controls for the Dash2Dock Lite extension."""
        schema_id = "org.gnome.shell.extensions.dash2dock-lite"
        try:
            schema_dir = Path("/usr/share/gnome-shell/extensions/dash2dock-lite@icedman.github.com/schemas")
            schema_source = Gio.SettingsSchemaSource.new_from_directory(
                str(schema_dir),
                Gio.SettingsSchemaSource.get_default(),
                False,
            )
            schema = schema_source.lookup(schema_id, False)
            if schema is None:
                raise RuntimeError(f"Settings schema not found: {schema_id}")
            settings = Gio.Settings.new_full(schema, None, None)
        except Exception:
            box = self.page(
                "Dock",
                "The Zenova dock settings schema is not available. Make sure Dash2Dock Lite is installed.",
            )
            box.append(self.card("Dock settings unavailable", "The dock extension or its settings schema could not be found."))
            return box

        content = self.page(
            "Dock",
            "Personalize the floating dock. Changes are saved immediately to your user settings.",
        )
        status = Gtk.Label(label="Changes apply immediately.")
        controls = []
        status.add_css_class("muted")
        status.set_xalign(0)
        content.append(status)

        def add_switch(title, description, key):
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=18)
            labels = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
            labels.set_hexpand(True)
            name = Gtk.Label(label=title)
            name.set_xalign(0)
            detail = Gtk.Label(label=description)
            detail.set_xalign(0)
            detail.set_wrap(True)
            detail.add_css_class("muted")
            labels.append(name)
            labels.append(detail)
            control = Gtk.Switch()
            control.set_valign(Gtk.Align.CENTER)
            control.set_active(settings.get_boolean(key))
            controls.append((control, key, "boolean"))
            control.connect(
                "notify::active",
                lambda widget, _pspec, setting_key=key: (
                    settings.set_boolean(setting_key, widget.get_active()),
                    status.set_text("Saved."),
                ),
            )
            row.append(labels)
            row.append(control)
            content.append(row)
            content.append(Gtk.Separator())

        def add_scale(title, description, key, minimum, maximum, step, digits=2):
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=18)
            labels = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
            labels.set_hexpand(True)
            name = Gtk.Label(label=title)
            name.set_xalign(0)
            detail = Gtk.Label(label=description)
            detail.set_xalign(0)
            detail.set_wrap(True)
            detail.add_css_class("muted")
            labels.append(name)
            labels.append(detail)
            control = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, minimum, maximum, step)
            control.set_digits(digits)
            control.set_draw_value(True)
            control.set_hexpand(False)
            control.set_size_request(220, -1)
            control.set_valign(Gtk.Align.CENTER)
            current_value = settings.get_double(key)
            control.set_value(current_value)
            controls.append((control, key, "double"))
            control.connect(
                "value-changed",
                lambda widget, setting_key=key: (
                    settings.set_double(setting_key, widget.get_value()),
                    status.set_text("Saved. The Dock extension receives this change immediately."),
                ),
            )
            row.append(labels)
            row.append(control)
            content.append(row)
            content.append(Gtk.Separator())

        # Position values are confirmed by Dash2Dock Lite's installed preferences UI:
        # 0=Bottom, 1=Left, 2=Right, 3=Top.
        position_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=18)
        position_labels = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        position_labels.set_hexpand(True)
        position_title = Gtk.Label(label="Dock position")
        position_title.set_xalign(0)
        position_detail = Gtk.Label(label="Choose which screen edge holds the Dock.")
        position_detail.set_xalign(0)
        position_detail.set_wrap(True)
        position_detail.add_css_class("muted")
        position_labels.append(position_title)
        position_labels.append(position_detail)
        position = Gtk.DropDown.new_from_strings(["Bottom", "Left", "Right", "Top"])
        position.set_selected(max(0, min(3, settings.get_int("dock-location"))))
        position.set_valign(Gtk.Align.CENTER)
        controls.append((position, "dock-location", "integer"))
        position.connect(
            "notify::selected",
            lambda widget, _pspec: (
                settings.set_int("dock-location", widget.get_selected()),
                status.set_text("Saved. The Dock is repositioned by the extension."),
            ),
        )
        position_row.append(position_labels)
        position_row.append(position)
        content.append(position_row)
        content.append(Gtk.Separator())

        add_scale("Icon size", "Smaller icons use less screen space. Recommended: 36–44 px.", "icon-size", 24, 64, 1, 0)
        add_scale("Hover magnification", "How much icons grow when the pointer moves over the dock.", "animation-magnify", 0, 0.8, 0.05)
        add_scale("Launch bounce", "Adjust the bounce height when opening an application.", "animation-bounce-height", 0, 1.5, 0.05)
        add_scale("Dock spacing", "Space between dock icons.", "icon-spacing", 0, 1.5, 0.05)
        add_scale("Dock padding", "Space around the icons inside the dock.", "dock-padding", 0, 1.5, 0.05)
        add_scale("Auto-hide speed", "How quickly the dock hides and appears.", "autohide-speed", 0.05, 1.0, 0.05)

        content.append(Gtk.Separator())
        add_switch("Enable dock animations", "Master switch for dock animations and effects.", "animate-icons")
        add_switch("Hover icon animation", "Animate and magnify icons when you point at them.", "animate-icons-unmute")
        add_switch("Application launch animation", "Play an animation when an application opens.", "open-app-animation")
        add_switch("Automatically hide dock", "Hide the dock until you move the pointer to its screen edge.", "autohide-dash")
        add_switch("Show trash icon", "Display the dynamic trash icon in the dock.", "trash-icon")

        reset = Gtk.Button(label="Restore dock defaults")
        reset.add_css_class("action")
        reset.set_halign(Gtk.Align.START)
        reset.connect("clicked", lambda _button: self.reset_dock_settings(settings, status, controls))
        content.append(reset)

        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.set_child(content)
        return scroller

    def reset_dock_settings(self, settings, status, controls):
        keys = [
            "icon-size", "animation-magnify", "animation-bounce-height",
            "icon-spacing", "dock-padding", "autohide-speed", "dock-location",
            "animate-icons", "animate-icons-unmute", "open-app-animation",
            "autohide-dash", "trash-icon",
        ]
        for key in keys:
            settings.reset(key)
        for widget, key, kind in controls:
            if kind == "boolean":
                widget.set_active(settings.get_boolean(key))
            elif kind == "integer":
                widget.set_selected(settings.get_int(key))
            else:
                widget.set_value(settings.get_double(key))
        status.set_text("Dock defaults restored.")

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
        grid = Gtk.Grid(column_spacing=12, row_spacing=12)
        grid.attach(self.card("AppArmor service", apparmor), 0, 0, 1, 1)
        grid.attach(self.card("Firewall service", firewall), 1, 0, 1, 1)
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
            ("Desktop foundation", "GNOME Shell, Mutter and Wayland"),
            ("Project", "Zenova OS"),
        ])


if __name__ == "__main__":
    raise SystemExit(ControlCenter().run())

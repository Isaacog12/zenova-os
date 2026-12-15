#!/usr/bin/python3
"""Zenova's first native Wayland dock prototype.

Runs as the logged-in user. It never performs privileged operations.
"""
from __future__ import annotations

import shutil
import subprocess

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gtk4LayerShell", "1.0")
from gi.repository import Gtk, Gdk, GLib, Gtk4LayerShell as LayerShell

from settings import apply_gtk_preferences, load_settings, theme_css


CSS = b"""
window { background: transparent; }
.dock {
  background: rgba(17, 22, 39, 0.90);
  border: 1px solid rgba(154, 164, 214, 0.32);
  border-radius: 22px;
  padding: 8px 12px 9px 12px;
}
.dock-button {
  background: transparent;
  border: 0;
  border-radius: 13px;
  padding: 3px;
  min-width: 48px;
  min-height: 48px;
}
.dock-button:hover { background: rgba(255,255,255,0.10); }
.running-indicator { color: #35c7b0; font-size: 10px; margin-top: -5px; }
.dock-edge { background: rgba(139,124,255,0.95); border-radius: 3px; min-width: 3px; min-height: 3px; }
.dock-separator {
  background: rgba(190, 198, 232, 0.35);
  min-width: 1px;
  min-height: 34px;
  margin: 0 5px;
}
"""


APPS = [
    ("Launcher", "view-app-grid-symbolic", ["python3", "/usr/lib/zenova/launcher.py"]),
    ("Files", "system-file-manager", ["thunar"]),
    ("Browser", "web-browser", ["firefox-esr"]),
    ("Software", "system-software-install", ["gnome-software"]),
    ("Settings", "preferences-system", ["python3", "/usr/lib/zenova/control_center.py"]),
    ("Terminal", "utilities-terminal", ["foot"]),
]


def launch(command: list[str]) -> None:
    executable = shutil.which(command[0])
    if not executable:
        return
    try:
        subprocess.Popen(
            [executable, *command[1:]],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
    except OSError:
        pass


class ZenovaDock(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="name.zenova.Dock")
        self.window = None
        self.images: list[Gtk.Image] = []
        self.indicators: list[Gtk.Label] = []
        self.target_sizes: list[float] = []
        self.animation_source = 0
        self.buttons: list[Gtk.Button] = []
        all_preferences = load_settings()
        self.preferences = all_preferences.get("dock", {})
        self.reduced_motion = all_preferences.get("appearance", {}).get("reduced_motion", False)
        self.icon_size = int(self.preferences.get("icon_size", 42))
        self.magnification = bool(self.preferences.get("magnification", True)) and not self.reduced_motion
        self.auto_hide = bool(self.preferences.get("auto_hide", False))
        self.edge_reveal = bool(self.preferences.get("edge_reveal", True))
        self.hide_source = 0
        self.edge_window = None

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
            Gtk.StyleContext.add_provider_for_display(
                display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            )
            theme_provider = Gtk.CssProvider()
            theme_provider.load_from_data(theme_css(preferences))
            Gtk.StyleContext.add_provider_for_display(display, theme_provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1)

        window = Gtk.ApplicationWindow(application=self, title="Zenova Dock")
        window.set_decorated(False)
        window.set_resizable(False)
        position = self.preferences.get("position", "bottom")
        window.set_default_size(72, 390) if position in {"left", "right"} else window.set_default_size(390, 72)

        LayerShell.init_for_window(window)
        LayerShell.set_namespace(window, "zenova-dock")
        LayerShell.set_layer(window, LayerShell.Layer.TOP)
        LayerShell.set_anchor(window, LayerShell.Edge.BOTTOM, position == "bottom")
        LayerShell.set_anchor(window, LayerShell.Edge.LEFT, position == "left")
        LayerShell.set_anchor(window, LayerShell.Edge.RIGHT, position == "right")
        if position == "left":
            LayerShell.set_anchor(window, LayerShell.Edge.TOP, True)
            LayerShell.set_anchor(window, LayerShell.Edge.BOTTOM, True)
            LayerShell.set_margin(window, LayerShell.Edge.LEFT, 12)
        elif position == "right":
            LayerShell.set_anchor(window, LayerShell.Edge.TOP, True)
            LayerShell.set_anchor(window, LayerShell.Edge.BOTTOM, True)
            LayerShell.set_margin(window, LayerShell.Edge.RIGHT, 12)
        else:
            LayerShell.set_margin(window, LayerShell.Edge.BOTTOM, 12)
        LayerShell.set_exclusive_zone(window, -1)
        LayerShell.set_keyboard_mode(window, LayerShell.KeyboardMode.NONE)

        vertical = position in {"left", "right"}
        dock = Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL, spacing=5)
        dock.add_css_class("dock")
        dock.set_halign(Gtk.Align.CENTER)
        dock.set_valign(Gtk.Align.CENTER)

        for index, (label, icon_name, command) in enumerate(APPS):
            if index == 4:
                separator = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL if vertical else Gtk.Orientation.VERTICAL)
                separator.add_css_class("dock-separator")
                dock.append(separator)

            button = Gtk.Button()
            button.set_tooltip_text(label)
            button.add_css_class("dock-button")
            image = Gtk.Image.new_from_icon_name(icon_name)
            image.set_pixel_size(self.icon_size)
            indicator = Gtk.Label(label="●")
            indicator.add_css_class("running-indicator")
            indicator.set_visible(False)
            item = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
            item.append(image)
            item.append(indicator)
            button.set_child(item)
            button.connect("clicked", lambda _button, cmd=command: launch(cmd))

            motion = Gtk.EventControllerMotion()
            motion.connect("enter", self.on_enter, index)
            motion.connect("leave", self.on_leave)
            button.add_controller(motion)

            self.buttons.append(button)
            self.images.append(image)
            self.indicators.append(indicator)
            self.target_sizes.append(float(self.icon_size))
            dock.append(button)

        window.set_child(dock)
        self.window = window
        GLib.timeout_add_seconds(2, self.refresh_running_indicators)
        self.refresh_running_indicators()
        motion = Gtk.EventControllerMotion()
        motion.connect("enter", self.on_dock_enter)
        motion.connect("leave", self.on_dock_leave)
        dock.add_controller(motion)
        if self.auto_hide and self.edge_reveal:
            self.create_edge_revealer(position)
            self.edge_window.present()
        else:
            window.present()

    def refresh_running_indicators(self):
        """Best-effort process indicators; Waybar remains the task switcher."""
        import os
        running = []
        try:
            for entry in os.scandir("/proc"):
                if not entry.name.isdigit():
                    continue
                try:
                    with open(f"/proc/{entry.name}/cmdline", "rb") as handle:
                        command = handle.read(4096).replace(b"\\0", b" ").decode(errors="ignore").lower()
                    if command:
                        running.append(command)
                except OSError:
                    continue
        except OSError:
            return GLib.SOURCE_CONTINUE
        matches = {
            "Launcher": lambda cmd: "zenova/launcher.py" in cmd,
            "Files": lambda cmd: "thunar" in cmd,
            "Browser": lambda cmd: "firefox" in cmd,
            "Software": lambda cmd: "gnome-software" in cmd,
            "Settings": lambda cmd: "zenova/control_center.py" in cmd,
            "Terminal": lambda cmd: "foot" in cmd,
        }
        for (label, _icon, _command), indicator in zip(APPS, self.indicators):
            indicator.set_visible(any(matches[label](cmd) for cmd in running))
        return GLib.SOURCE_CONTINUE
    def create_edge_revealer(self, position):
        edge = Gtk.ApplicationWindow(application=self, title="Zenova Dock Edge")
        edge.set_decorated(False)
        edge.set_resizable(False)
        edge.set_opacity(0.18)
        if position in {"left", "right"}:
            edge.set_default_size(3, 72)
        else:
            edge.set_default_size(72, 3)
        LayerShell.init_for_window(edge)
        LayerShell.set_namespace(edge, "zenova-dock-edge")
        LayerShell.set_layer(edge, LayerShell.Layer.TOP)
        LayerShell.set_anchor(edge, LayerShell.Edge.BOTTOM, position == "bottom")
        LayerShell.set_anchor(edge, LayerShell.Edge.LEFT, position == "left")
        LayerShell.set_anchor(edge, LayerShell.Edge.RIGHT, position == "right")
        LayerShell.set_exclusive_zone(edge, -1)
        LayerShell.set_keyboard_mode(edge, LayerShell.KeyboardMode.NONE)
        edge_content = Gtk.Box()
        edge_content.add_css_class("dock-edge")
        edge.set_child(edge_content)
        motion = Gtk.EventControllerMotion()
        motion.connect("enter", lambda *_: self.reveal_dock())
        motion.connect("leave", self.on_dock_leave)
        edge.add_controller(motion)
        self.edge_window = edge

    def reveal_dock(self):
        if self.hide_source:
            GLib.source_remove(self.hide_source)
            self.hide_source = 0
        if self.window:
            self.window.present()

    def on_dock_enter(self, *_):
        if self.hide_source:
            GLib.source_remove(self.hide_source)
            self.hide_source = 0

    def on_dock_leave(self, *_):
        if self.auto_hide and self.hide_source == 0:
            self.hide_source = GLib.timeout_add(650, self.hide_dock)

    def hide_dock(self):
        self.hide_source = 0
        if self.auto_hide and self.window:
            self.window.set_visible(False)
        return GLib.SOURCE_REMOVE

    def animate_to(self, targets):
        self.target_sizes = [float(value) for value in targets]
        if self.animation_source == 0:
            self.animation_source = GLib.timeout_add(16, self.animate_magnification)

    def animate_magnification(self):
        settled = True
        for image, target in zip(self.images, self.target_sizes):
            current = float(image.get_pixel_size())
            difference = target - current
            if abs(difference) > 0.8:
                image.set_pixel_size(max(1, round(current + difference * 0.32)))
                settled = False
            else:
                image.set_pixel_size(round(target))
        if settled:
            self.animation_source = 0
            return GLib.SOURCE_REMOVE
        return GLib.SOURCE_CONTINUE

    def on_enter(self, _controller, _x, _y, index):
        if not self.magnification:
            return
        targets = []
        for position in range(len(self.images)):
            distance = abs(position - index)
            targets.append(self.icon_size + 18 if distance == 0 else self.icon_size + 9 if distance == 1 else self.icon_size)
        self.animate_to(targets)

    def on_leave(self, _controller):
        self.animate_to([self.icon_size] * len(self.images))


if __name__ == "__main__":
    raise SystemExit(ZenovaDock().run())

#!/usr/bin/python3
"""Zenova application launcher: searchable GTK4 application grid."""
from __future__ import annotations

import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, Gio, GLib


CSS = b"""
window {
  background: #101629;
  color: #eef0ff;
  border: 1px solid rgba(154,164,214,0.35);
  border-radius: 22px;
}
.launcher-root { padding: 22px; }
.brand { color: #b1a4ff; font-size: 20px; font-weight: 750; }
.subtitle { color: #aab6d5; font-size: 12px; }
searchentry {
  color: #f5f4ff;
  background: #1b2540;
  border: 1px solid #3b4770;
  border-radius: 13px;
  padding: 9px 12px;
  min-height: 28px;
}
flowbox { padding: 12px 2px; }
.app-tile {
  color: #e9ecff;
  background: transparent;
  border: 1px solid transparent;
  border-radius: 14px;
  min-width: 104px;
  min-height: 105px;
  padding: 12px 7px;
}
.app-tile:hover, .app-tile:focus {
  background: rgba(119,104,248,0.18);
  border-color: rgba(155,143,255,0.42);
}
.app-name { color: #e9ecff; font-size: 11px; }
.close-button {
  color: #dce4ff;
  background: #263252;
  border-radius: 10px;
}
"""


class ZenovaLauncher(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="name.zenova.Launcher")
        self.window = None
        self.flow = None
        self.apps = {}

    def do_activate(self):
        if self.window:
            self.window.present()
            return

        display = Gdk.Display.get_default()
        provider = Gtk.CssProvider()
        provider.load_from_data(CSS)
        if display:
            Gtk.StyleContext.add_provider_for_display(
                display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            )

        window = Gtk.ApplicationWindow(application=self, title="Zenova")
        window.set_default_size(760, 590)
        window.set_decorated(False)
        window.set_resizable(True)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        root.set_margin_top(20)
        root.set_margin_bottom(16)
        root.set_margin_start(22)
        root.set_margin_end(22)
        root.add_css_class("launcher-root")

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        brand_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        brand = Gtk.Label(label="◆  ZENOVA")
        brand.add_css_class("brand")
        brand.set_xalign(0)
        subtitle = Gtk.Label(label="Your applications")
        subtitle.add_css_class("subtitle")
        subtitle.set_xalign(0)
        brand_box.append(brand)
        brand_box.append(subtitle)
        header.append(brand_box)
        spacer = Gtk.Box()
        spacer.set_hexpand(True)
        header.append(spacer)
        close = Gtk.Button(label="Close")
        close.add_css_class("close-button")
        close.connect("clicked", lambda *_: window.close())
        header.append(close)
        root.append(header)

        self.search = Gtk.SearchEntry()
        self.search.set_placeholder_text("Search apps...")
        self.search.connect("search-changed", self.on_search_changed)
        root.append(self.search)

        self.flow = Gtk.FlowBox()
        self.flow.set_selection_mode(Gtk.SelectionMode.NONE)
        self.flow.set_homogeneous(True)
        self.flow.set_min_children_per_line(3)
        self.flow.set_max_children_per_line(6)
        self.flow.set_row_spacing(8)
        self.flow.set_column_spacing(8)
        self.flow.set_filter_func(self.filter_app)

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_vexpand(True)
        scroll.set_child(self.flow)
        root.append(scroll)

        footer = Gtk.Label(label="Type to search  ·  Esc to close")
        footer.add_css_class("subtitle")
        footer.set_xalign(0)
        root.append(footer)

        key_controller = Gtk.EventControllerKey()
        key_controller.connect("key-pressed", self.on_key_pressed)
        window.add_controller(key_controller)

        window.set_child(root)
        self.window = window
        self.load_apps()
        window.present()
        self.search.grab_focus()

    def load_apps(self):
        for app in sorted(Gio.AppInfo.get_all(), key=lambda item: item.get_display_name().casefold()):
            try:
                if not app.should_show():
                    continue
                name = app.get_display_name().strip()
                if not name:
                    continue
                button = Gtk.Button()
                button.add_css_class("app-tile")
                content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
                content.set_halign(Gtk.Align.CENTER)
                icon = app.get_icon()
                image = Gtk.Image.new_from_gicon(icon) if icon else Gtk.Image.new_from_icon_name("application-x-executable")
                image.set_pixel_size(42)
                content.append(image)
                label = Gtk.Label(label=name)
                label.add_css_class("app-name")
                label.set_wrap(True)
                label.set_max_width_chars(15)
                label.set_justify(Gtk.Justification.CENTER)
                content.append(label)
                button.set_child(content)
                button.set_tooltip_text(name)
                self.apps[button] = app
                button.connect("clicked", self.launch_app)
                self.flow.append(button)
                self.apps.append(button)
            except (AttributeError, GLib.Error):
                continue

    def filter_app(self, child):
        button = child.get_child()
        query = self.search.get_text().strip().casefold()
        if not query:
            return True
        app = self.apps.get(button)
        if app is None:
            return False
        name = app.get_display_name().casefold()
        executable = (app.get_executable() or "").casefold()
        return query in name or query in executable

    def on_search_changed(self, _entry):
        self.flow.invalidate_filter()

    def launch_app(self, button):
        app = self.apps.get(button)
        if app is None:
            return
        try:
            app.launch([], None)
            if self.window:
                self.window.close()
        except GLib.Error as error:
            print(f"Zenova could not launch {app.get_display_name()}: {error}", flush=True)

    def on_key_pressed(self, _controller, keyval, _keycode, _state):
        if keyval == Gdk.KEY_Escape:
            if self.window:
                self.window.close()
            return True
        return False


if __name__ == "__main__":
    raise SystemExit(ZenovaLauncher().run())

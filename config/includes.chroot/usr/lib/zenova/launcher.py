#!/usr/bin/python3
"""Zenova Launchpad: searchable grid of installed desktop applications."""
from __future__ import annotations

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gio, Gtk, Gdk, Pango


CSS = b"""
window { background: rgba(9, 14, 29, 0.98); color: #edf1ff; }
.launcher-shell { padding: 24px; }
.launcher-title { color: #f4f6ff; font-size: 27px; font-weight: 700; }
.launcher-subtitle { color: #9eafd3; font-size: 12px; }
searchentry { min-height: 42px; border-radius: 14px; padding: 4px 12px; }
flowbox { padding: 12px 4px; }
.launcher-app { background: transparent; color: #e8edff; border: 1px solid transparent; border-radius: 15px; padding: 14px 8px; min-width: 104px; min-height: 104px; transition: background-color 180ms ease, border-color 180ms ease; }
.launcher-app:hover { background: #202d4b; border-color: #5369a6; }
.launcher-app label { color: #e8edff; font-size: 11px; }
"""

class ZenovaLauncher(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="name.zenova.Launcher")
        self.flow = None

    def do_activate(self):
        display = Gdk.Display.get_default()
        if display:
            provider = Gtk.CssProvider()
            provider.load_from_data(CSS)
            Gtk.StyleContext.add_provider_for_display(display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        window = Gtk.ApplicationWindow(application=self, title="Zenova Applications")
        window.set_default_size(920, 650)
        window.set_resizable(True)
        shell = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        shell.add_css_class("launcher-shell")

        heading = Gtk.Label(label="Applications")
        heading.add_css_class("launcher-title")
        heading.set_xalign(0)
        shell.append(heading)
        subtitle = Gtk.Label(label="Find and launch an application")
        subtitle.add_css_class("launcher-subtitle")
        subtitle.set_xalign(0)
        shell.append(subtitle)

        search = Gtk.SearchEntry()
        search.set_placeholder_text("Search applications…")
        search.set_hexpand(True)
        shell.append(search)

        self.flow = Gtk.FlowBox()
        self.flow.set_selection_mode(Gtk.SelectionMode.NONE)
        self.flow.set_homogeneous(True)
        self.flow.set_min_children_per_line(3)
        self.flow.set_max_children_per_line(7)
        self.flow.set_row_spacing(12)
        self.flow.set_column_spacing(12)
        self.flow.set_filter_func(self.filter_app)

        scroller = Gtk.ScrolledWindow()
        scroller.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroller.set_vexpand(True)
        scroller.set_child(self.flow)
        shell.append(scroller)

        apps = []
        for app in Gio.AppInfo.get_all():
            app_id = app.get_id()
            if not app_id or not app.should_show():
                continue
            name = app.get_display_name() or app.get_name() or app_id
            apps.append((name.casefold(), name, app))
        for _, name, app in sorted(apps):
            card = Gtk.Button()
            card.add_css_class("launcher-app")
            card.set_tooltip_text(name)
            content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=9)
            content.set_halign(Gtk.Align.CENTER)
            icon = Gtk.Image.new_from_gicon(app.get_icon()) if app.get_icon() else Gtk.Image.new_from_icon_name("application-x-executable")
            icon.set_pixel_size(42)
            content.append(icon)
            label = Gtk.Label(label=name)
            label.set_wrap(True)
            label.set_ellipsize(Pango.EllipsizeMode.END)
            content.append(label)
            card.set_child(content)
            card.connect("clicked", self.launch_app, app, window)
            child = Gtk.FlowBoxChild()
            child.set_child(card)
            child.set_name(name.casefold())
            self.flow.append(child)

        search.connect("search-changed", self.on_search)
        window.set_child(shell)
        window.present()
        search.grab_focus()

    def filter_app(self, child, _user_data=None):
        query = self.query.casefold().strip() if hasattr(self, "query") else ""
        return not query or query in child.get_name()

    def on_search(self, entry):
        self.query = entry.get_text()
        self.flow.invalidate_filter()

    def launch_app(self, _button, app, window):
        try:
            app.launch([], None)
            window.close()
        except Exception as exc:
            print(f"Zenova launcher: could not launch {app.get_display_name()}: {exc}", flush=True)


if __name__ == "__main__":
    raise SystemExit(ZenovaLauncher().run())

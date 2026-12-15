#!/usr/bin/python3
"""Zenova application launcher with search, categories, favorites and recents."""
from __future__ import annotations

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, Gio, GLib

from settings import apply_gtk_preferences, load_settings, save_settings, theme_css

CSS = b"""
window { background: #101629; color: #eef0ff; }
.launcher-root { padding: 22px; }
.brand { color: #b1a4ff; font-size: 20px; font-weight: 750; }
.subtitle { color: #aab6d5; font-size: 12px; }
searchentry, dropdown { color: #f5f4ff; background: #1b2540; border: 1px solid #3b4770; border-radius: 12px; padding: 8px; }
.app-tile { background: #17213a; border: 1px solid #293653; border-radius: 15px; padding: 9px; min-width: 104px; min-height: 112px; }
.app-tile:hover { background: #253255; border-color: #7668f8; }
.app-name { color: #e9ecff; font-size: 11px; }
.star { color: #b8a9ff; background: transparent; border: 0; }
.close-button { color: #dce4ff; background: #263252; border-radius: 10px; }
"""

CATEGORIES = ["All apps", "Favorites", "Recent", "Internet", "Office", "Graphics", "AudioVideo", "Game", "Utility", "System", "Development"]


class ZenovaLauncher(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="name.zenova.Launcher")
        self.window = None
        self.flow = None
        self.apps = {}
        self.tiles = {}
        self.preferences = load_settings().get("launcher", {})
        self.favorites = set(self.preferences.get("favorites", []))
        self.recent = list(self.preferences.get("recent", []))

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
        window = Gtk.ApplicationWindow(application=self, title="Zenova")
        window.set_default_size(820, 640)
        window.set_default_width(560)
        window.set_resizable(True)
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=13)
        root.set_margin_top(20); root.set_margin_bottom(16)
        root.set_margin_start(22); root.set_margin_end(22)
        root.add_css_class("launcher-root")
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        brand_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        brand = Gtk.Label(label="◆  ZENOVA"); brand.add_css_class("brand"); brand.set_xalign(0)
        subtitle = Gtk.Label(label="Everything you need, in one place"); subtitle.add_css_class("subtitle"); subtitle.set_xalign(0)
        brand_box.append(brand); brand_box.append(subtitle); header.append(brand_box)
        spacer = Gtk.Box(); spacer.set_hexpand(True); header.append(spacer)
        close = Gtk.Button(label="Close"); close.add_css_class("close-button")
        close.connect("clicked", lambda *_: window.close()); header.append(close); root.append(header)

        self.search = Gtk.SearchEntry(placeholder_text="Search applications…")
        self.search.connect("search-changed", self.on_search_changed); root.append(self.search)
        self.category = Gtk.DropDown.new_from_strings(CATEGORIES)
        self.category.connect("notify::selected", lambda *_: self.flow.invalidate_filter())
        root.append(self.category)
        self.flow = Gtk.FlowBox()
        self.flow.set_selection_mode(Gtk.SelectionMode.NONE)
        self.flow.set_homogeneous(True)
        self.flow.set_min_children_per_line(2); self.flow.set_max_children_per_line(7)
        self.flow.set_row_spacing(10); self.flow.set_column_spacing(10)
        self.flow.set_filter_func(self.filter_app)
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_vexpand(True); scroll.set_child(self.flow); root.append(scroll)
        footer = Gtk.Label(label="Search · Browse categories · Star your favourites · Esc to close")
        footer.add_css_class("subtitle"); footer.set_xalign(0); root.append(footer)
        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", self.on_key_pressed); window.add_controller(keys)
        window.set_child(root); self.window = window
        self.load_apps(); window.present(); self.search.grab_focus()

    def load_apps(self):
        apps = sorted(Gio.AppInfo.get_all(), key=lambda app: (app.get_display_name() or "").casefold())
        for app in apps:
            try:
                if not app.should_show():
                    continue
                name = (app.get_display_name() or "").strip()
                app_id = app.get_id() or app.get_executable() or name
                if not name or app_id in self.tiles:
                    continue
                tile = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
                launch = Gtk.Button()
                launch.add_css_class("app-tile")
                content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=7)
                content.set_halign(Gtk.Align.CENTER)
                icon = app.get_icon()
                image = Gtk.Image.new_from_gicon(icon) if icon else Gtk.Image.new_from_icon_name("application-x-executable")
                image.set_pixel_size(40); content.append(image)
                label = Gtk.Label(label=name); label.add_css_class("app-name")
                label.set_wrap(True); label.set_max_width_chars(16); label.set_justify(Gtk.Justification.CENTER)
                content.append(label); launch.set_child(content)
                launch.set_tooltip_text(name); launch.connect("clicked", self.launch_app, app)
                tile.append(launch)
                star = Gtk.ToggleButton(label="★")
                star.add_css_class("star"); star.set_active(app_id in self.favorites)
                star.set_tooltip_text("Remove from favourites" if star.get_active() else "Add to favourites")
                star.connect("toggled", self.toggle_favorite, app_id)
                tile.append(star)
                self.apps[tile] = app
                self.tiles[app_id] = tile
                self.flow.append(tile)
            except (AttributeError, GLib.Error):
                continue

    def app_categories(self, app):
        raw = (app.get_categories() or "").split(";")
        return set(raw)

    def filter_app(self, child):
        tile = child.get_child()
        app = self.apps.get(tile)
        if app is None:
            return False
        query = self.search.get_text().strip().casefold()
        if query:
            name = (app.get_display_name() or "").casefold()
            executable = (app.get_executable() or "").casefold()
            if query not in name and query not in executable:
                return False
        selected = self.category.get_selected()
        mode = CATEGORIES[selected] if selected < len(CATEGORIES) else "All apps"
        app_id = app.get_id() or app.get_executable() or app.get_display_name()
        if mode == "Favorites" and app_id not in self.favorites:
            return False
        if mode == "Recent" and app_id not in self.recent:
            return False
        if mode not in {"All apps", "Favorites", "Recent"} and mode not in self.app_categories(app):
            return False
        return True

    def on_search_changed(self, _entry):
        self.flow.invalidate_filter()

    def toggle_favorite(self, button, app_id):
        if button.get_active():
            self.favorites.add(app_id)
        else:
            self.favorites.discard(app_id)
        save_settings({"launcher": {"favorites": sorted(self.favorites)}})
        button.set_tooltip_text("Remove from favourites" if button.get_active() else "Add to favourites")
        self.flow.invalidate_filter()

    def launch_app(self, _button, app):
        try:
            app_id = app.get_id() or app.get_executable() or app.get_display_name()
            self.recent = [app_id] + [item for item in self.recent if item != app_id]
            self.recent = self.recent[:20]
            save_settings({"launcher": {"recent": self.recent}})
            app.launch([], None)
            if self.window:
                self.window.close()
        except (GLib.Error, OSError, ValueError) as error:
            print(f"Zenova could not launch {app.get_display_name()}: {error}", flush=True)

    def on_key_pressed(self, _controller, keyval, _keycode, _state):
        if keyval == Gdk.KEY_Escape and self.window:
            self.window.close()
            return True
        return False


if __name__ == "__main__":
    raise SystemExit(ZenovaLauncher().run())

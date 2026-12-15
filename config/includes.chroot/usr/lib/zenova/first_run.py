#!/usr/bin/python3
"""Zenova first-run setup. Runs as the logged-in user; no privileged changes."""
from __future__ import annotations

import json
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

from settings import load_settings, save_settings

STATE = Path.home() / ".config" / "zenova" / "first-run.json"


class FirstRun(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="name.zenova.FirstRun")
        self.settings = load_settings()
        self.window = None

    def do_activate(self):
        if STATE.exists():
            self.quit()
            return
        self.window = Gtk.ApplicationWindow(application=self, title="Welcome to Zenova")
        self.window.set_default_size(620, 560)
        self.window.set_resizable(False)

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        root.set_margin_top(28); root.set_margin_bottom(24)
        root.set_margin_start(30); root.set_margin_end(30)

        brand = Gtk.Label(label="◆  Welcome to ZENOVA")
        brand.add_css_class("title-1"); brand.set_xalign(0)
        root.append(brand)
        intro = Gtk.Label(label="Let's get your desktop ready. You can change these choices later in Settings.")
        intro.set_wrap(True); intro.set_xalign(0)
        root.append(intro)

        root.append(Gtk.Label(label="Language", xalign=0))
        self.language = Gtk.DropDown.new_from_strings(["English (United States)", "English (United Kingdom)"])
        root.append(self.language)

        root.append(Gtk.Label(label="Keyboard layout", xalign=0))
        self.keyboard = Gtk.DropDown.new_from_strings(["English (US)", "English (UK)"])
        root.append(self.keyboard)

        root.append(Gtk.Label(label="Appearance", xalign=0))
        self.theme = Gtk.DropDown.new_from_strings(["Dark", "Light", "Follow system"])
        self.theme.set_selected({"dark": 0, "light": 1, "system": 2}.get(self.settings.get("appearance", {}).get("theme"), 0))
        root.append(self.theme)

        root.append(Gtk.Label(label="Accent color", xalign=0))
        self.accent = Gtk.DropDown.new_from_strings(["Violet", "Blue", "Teal"])
        self.accent.set_selected({"violet": 0, "blue": 1, "teal": 2}.get(self.settings.get("appearance", {}).get("accent"), 0))
        root.append(self.accent)

        self.reduced_motion = Gtk.CheckButton(label="Reduce animations for a calmer, lighter desktop")
        self.reduced_motion.set_active(bool(self.settings.get("appearance", {}).get("reduced_motion", False)))
        root.append(self.reduced_motion)

        self.privacy = Gtk.CheckButton(label="Show privacy and security tips during setup")
        self.privacy.set_active(True)
        root.append(self.privacy)

        self.status = Gtk.Label(label="Your choices are saved to your user profile.")
        self.status.set_xalign(0); self.status.set_wrap(True)
        root.append(self.status)

        actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        actions.set_halign(Gtk.Align.END)
        skip = Gtk.Button(label="Skip for now")
        skip.connect("clicked", self.finish, True)
        done = Gtk.Button(label="Finish setup")
        done.add_css_class("suggested-action")
        done.connect("clicked", self.finish, False)
        actions.append(skip); actions.append(done)
        root.append(actions)

        self.window.set_child(root)
        self.window.present()

    def finish(self, _button, skipped):
        themes = ["dark", "light", "system"]
        accents = ["violet", "blue", "teal"]
        try:
            save_settings({
                "appearance": {
                    "theme": themes[self.theme.get_selected()],
                    "accent": accents[self.accent.get_selected()],
                    "reduced_motion": self.reduced_motion.get_active(),
                },
                "first_run": {
                    "completed": True,
                    "skipped": bool(skipped),
                    "language": self.language.get_selected(),
                    "keyboard": self.keyboard.get_selected(),
                    "show_privacy_tips": self.privacy.get_active(),
                },
            })
            STATE.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            STATE.write_text(json.dumps({"completed": True, "skipped": bool(skipped)}, indent=2) + "\n", encoding="utf-8")
            self.window.close()
            self.quit()
        except (OSError, ValueError) as error:
            self.status.set_text(f"Could not save setup: {error}")


if __name__ == "__main__":
    raise SystemExit(FirstRun().run())

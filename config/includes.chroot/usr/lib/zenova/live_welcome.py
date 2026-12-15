#!/usr/bin/python3
"""Graphical welcome center shown automatically in Zenova Live Mode."""
from __future__ import annotations

import subprocess
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, Gtk

CSS = b"""
window { background: #0b1020; color: #eef0ff; }
.hero { background: linear-gradient(135deg, #171d38, #282052); border: 1px solid #39436c; border-radius: 22px; padding: 28px; }
.brand { color: #b9adff; font-size: 14px; font-weight: 700; letter-spacing: 3px; }
.heading { color: #ffffff; font-size: 34px; font-weight: 800; }
.subtitle { color: #c6cde6; font-size: 15px; }
.panel { background: #141e35; border: 1px solid #293653; border-radius: 15px; padding: 18px; }
.panel-title { color: #ffffff; font-size: 17px; font-weight: 700; }
.muted { color: #aab6d5; }
button { min-height: 44px; padding: 8px 16px; border-radius: 10px; }
button.primary { background: #7668e8; color: #ffffff; font-weight: 700; }
button.secondary { background: #253251; color: #edf0ff; }
"""

def launch(command: list[str]) -> bool:
    try:
        subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)
        return True
    except OSError:
        return False


class LiveWelcome(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="name.zenova.LiveWelcome")
        self.window = None
        self.status = None

    def do_activate(self):
        if self.window:
            self.window.present()
            return
        display = Gdk.Display.get_default()
        if display:
            provider = Gtk.CssProvider()
            provider.load_from_data(CSS)
            Gtk.StyleContext.add_provider_for_display(
                display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
            )

        self.window = Gtk.ApplicationWindow(application=self, title="Welcome to Zenova")
        self.window.set_default_size(900, 680)
        self.window.set_resizable(True)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        outer.set_margin_top(24)
        outer.set_margin_bottom(24)
        outer.set_margin_start(28)
        outer.set_margin_end(28)

        hero = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        hero.add_css_class("hero")
        brand = Gtk.Label(label="◆  Z E N O V A")
        brand.add_css_class("brand")
        brand.set_xalign(0)
        hero.append(brand)
        title = Gtk.Label(label="A new way to use your computer.")
        title.add_css_class("heading")
        title.set_xalign(0)
        title.set_wrap(True)
        hero.append(title)
        subtitle = Gtk.Label(
            label="Welcome to the Zenova live environment. You can explore the desktop "
                  "without changing your computer, or start the guided installer when ready."
        )
        subtitle.add_css_class("subtitle")
        subtitle.set_xalign(0)
        subtitle.set_wrap(True)
        hero.append(subtitle)
        outer.append(hero)

        cards = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
        cards.set_homogeneous(True)
        cards.append(self.info_card(
            "Install Zenova",
            "Open the graphical installer, choose your target disk or partition, "
            "review the exact changes, and confirm before installation."
        ))
        cards.append(self.info_card(
            "Try the desktop",
            "Explore the Zenova desktop, open apps, check your hardware and see "
            "how the system feels. Live Mode does not install to your disk."
        ))
        outer.append(cards)

        actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        install = Gtk.Button(label="Install Zenova")
        install.add_css_class("primary")
        install.connect("clicked", self.install)
        actions.append(install)
        explore = Gtk.Button(label="Explore Zenova")
        explore.add_css_class("secondary")
        explore.connect("clicked", self.explore)
        actions.append(explore)
        recovery = Gtk.Button(label="Recovery Center")
        recovery.add_css_class("secondary")
        recovery.connect("clicked", self.recovery)
        actions.append(recovery)
        personalize = Gtk.Button(label="Personalize desktop")
        personalize.add_css_class("secondary")
        personalize.connect("clicked", self.personalize)
        actions.append(personalize)
        outer.append(actions)

        self.status = Gtk.Label(
            label="Before installing: back up important files, connect your laptop to power, "
                  "and disconnect drives you do not want to change."
        )
        self.status.add_css_class("muted")
        self.status.set_xalign(0)
        self.status.set_wrap(True)
        outer.append(self.status)

        self.window.set_child(outer)
        self.window.present()

    def info_card(self, title: str, detail: str):
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=9)
        card.add_css_class("panel")
        heading = Gtk.Label(label=title)
        heading.add_css_class("panel-title")
        heading.set_xalign(0)
        card.append(heading)
        body = Gtk.Label(label=detail)
        body.add_css_class("muted")
        body.set_xalign(0)
        body.set_wrap(True)
        card.append(body)
        return card

    def install(self, *_):
        if not Path("/usr/bin/calamares").is_file():
            self.status.set_text("The graphical installer is missing from this image. Do not continue with installation.")
            return
        if launch(["pkexec", "calamares"]):
            self.window.close()
        else:
            self.status.set_text("Could not start the installer. Check the live-session authentication agent.")

    def explore(self, *_):
        self.window.close()

    def recovery(self, *_):
        if launch(["python3", "/usr/lib/zenova/recovery_center.py"]):
            self.window.close()
        else:
            self.status.set_text("Could not open the Recovery Center.")

    def personalize(self, *_):
        if launch(["python3", "/usr/lib/zenova/first_run.py"]):
            self.window.close()
        else:
            self.status.set_text("Could not open desktop personalization.")


if __name__ == "__main__":
    if "boot=live" not in Path("/proc/cmdline").read_text(encoding="utf-8"):
        raise SystemExit("Zenova Live Welcome is only available in Live Mode.")
    raise SystemExit(LiveWelcome().run())

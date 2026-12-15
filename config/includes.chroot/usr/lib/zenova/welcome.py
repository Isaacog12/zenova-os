#!/usr/bin/python3
"""Zenova Welcome: first-launch guide and quick links."""
import subprocess
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

class Welcome(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="name.zenova.Welcome")
        self.window = None

    def do_activate(self):
        if self.window:
            self.window.present()
            return
        self.window = Gtk.ApplicationWindow(application=self, title="Welcome to Zenova")
        self.window.set_default_size(720, 560)
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        root.set_margin_top(30); root.set_margin_bottom(28)
        root.set_margin_start(32); root.set_margin_end(32)
        title = Gtk.Label(label="Welcome to Zenova")
        title.add_css_class("title-1"); title.set_xalign(0)
        root.append(title)
        intro = Gtk.Label(label="A new era of computing. Set up your workspace, connect your devices and explore your applications.")
        intro.set_wrap(True); intro.set_xalign(0)
        root.append(intro)
        for heading, detail, command in [
            ("Personalize your desktop", "Choose a theme, accent colour, text size and dock preferences.", ["python3", "/usr/lib/zenova/control_center.py"]),
            ("Connect to Wi-Fi and Bluetooth", "Manage wireless networks and nearby accessories.", ["nm-connection-editor"]),
            ("Explore applications", "Find and install software from the App Store.", ["gnome-software"]),
            ("Share with your phone", "Send files between Zenova, iPhone and Android using Zenova Share.", ["python3", "/usr/lib/zenova/zenova-share.py"]),
            ("Check your hardware", "Review drivers, firmware and laptop compatibility.", ["python3", "/usr/lib/zenova/hardware_manager.py"]),
        ]:
            card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            label = Gtk.Label(label=heading); label.set_xalign(0); label.add_css_class("title-3")
            card.append(label)
            desc = Gtk.Label(label=detail); desc.set_xalign(0); desc.set_wrap(True)
            card.append(desc)
            button = Gtk.Button(label="Open")
            button.set_halign(Gtk.Align.START)
            button.connect("clicked", lambda _b, cmd=command: subprocess.Popen(cmd, start_new_session=True))
            card.append(button)
            root.append(card)
        self.window.set_child(root)
        self.window.present()

if __name__ == "__main__":
    raise SystemExit(Welcome().run())

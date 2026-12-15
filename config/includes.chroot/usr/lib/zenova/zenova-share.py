#!/usr/bin/python3
"""Zenova Share: local-network sharing companion for phones and computers."""
import shutil
import subprocess
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

APP_ID = "org.localsend.localsend_app"

class ShareApp(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="name.zenova.Share")
        self.window = None

    def do_activate(self):
        if self.window:
            self.window.present()
            return
        self.window = Gtk.ApplicationWindow(application=self, title="Zenova Share")
        self.window.set_default_size(560, 420)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        box.set_margin_top(28); box.set_margin_bottom(26)
        box.set_margin_start(28); box.set_margin_end(28)
        title = Gtk.Label(label="Share with nearby devices")
        title.add_css_class("title-1"); title.set_xalign(0)
        box.append(title)
        text = Gtk.Label(label="Send photos, videos and documents between Zenova, iPhone, iPad and Android devices over the same local Wi-Fi network. No cloud account is required when using LocalSend.")
        text.set_wrap(True); text.set_xalign(0)
        box.append(text)
        note = Gtk.Label(label="Both devices need LocalSend installed and open. iPhones may need the app kept in the foreground to be discoverable. This is an AirDrop-like cross-platform feature, not Apple's proprietary AirDrop protocol.")
        note.set_wrap(True); note.set_xalign(0)
        box.append(note)
        launch = Gtk.Button(label="Open LocalSend")
        launch.add_css_class("suggested-action"); launch.set_halign(Gtk.Align.START)
        launch.connect("clicked", self.open_localsend)
        box.append(launch)
        install = Gtk.Button(label="Install LocalSend from Flathub…")
        install.set_halign(Gtk.Align.START)
        install.connect("clicked", self.install_localsend)
        box.append(install)
        self.status = Gtk.Label(label="LocalSend is an optional app. Install it on your phones from their official app stores.")
        self.status.set_wrap(True); self.status.set_xalign(0)
        box.append(self.status)
        self.window.set_child(box)
        self.window.present()

    def open_localsend(self, *_):
        if shutil.which("flatpak"):
            installed = subprocess.run(["flatpak", "info", "--user", APP_ID],
                                       capture_output=True, text=True, check=False)
            if installed.returncode == 0:
                subprocess.Popen(["flatpak", "run", APP_ID], start_new_session=True)
                return
        self.status.set_text("LocalSend is not installed yet. Install it using the button below.")

    def install_localsend(self, *_):
        if not shutil.which("flatpak") or not shutil.which("foot"):
            self.status.set_text("Flatpak and the Zenova Terminal are required for the optional LocalSend install.")
            return
        command = "flatpak remote-add --user --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo && flatpak install --user flathub org.localsend.localsend_app"
        subprocess.Popen(["foot", "-e", "sh", "-lc", command], start_new_session=True)
        self.status.set_text("Review the Flathub prompt in the terminal and approve the installation if you trust the source.")

if __name__ == "__main__":
    raise SystemExit(ShareApp().run())

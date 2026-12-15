#!/usr/bin/python3
"""Zenova App Store front end for Debian and optional per-user Flathub apps."""
import shutil
import subprocess
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

FLATHUB = "https://dl.flathub.org/repo/flathub.flatpakrepo"

class AppStore(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="name.zenova.AppStore")
        self.window = None
        self.status = None

    def do_activate(self):
        if self.window:
            self.window.present()
            return
        self.window = Gtk.ApplicationWindow(application=self, title="Zenova App Store")
        self.window.set_default_size(620, 460)
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        root.set_margin_top(28); root.set_margin_bottom(26)
        root.set_margin_start(28); root.set_margin_end(28)
        title = Gtk.Label(label="Zenova App Store")
        title.add_css_class("title-1"); title.set_xalign(0)
        root.append(title)
        intro = Gtk.Label(label="Discover software from your configured Debian repositories and, if you choose, the Flathub catalogue. Review the source and permissions before installing applications.")
        intro.set_wrap(True); intro.set_xalign(0)
        root.append(intro)
        catalog = Gtk.Button(label="Browse available applications")
        catalog.add_css_class("suggested-action"); catalog.set_halign(Gtk.Align.START)
        catalog.connect("clicked", self.open_catalog)
        root.append(catalog)
        remote = Gtk.Button(label="Enable Flathub catalogue for this user…")
        remote.set_halign(Gtk.Align.START)
        remote.connect("clicked", self.enable_flathub)
        root.append(remote)
        local = Gtk.Button(label="Install a downloaded .deb package")
        local.set_halign(Gtk.Align.START)
        local.connect("clicked", lambda *_: subprocess.Popen(["python3", "/usr/lib/zenova/software_installer.py"], start_new_session=True))
        root.append(local)
        note = Gtk.Label(label="Flathub is an optional third-party software source. Enabling it adds a user-level remote; it does not install applications automatically. Debian packages use the configured, signature-verified repositories.")
        note.set_wrap(True); note.set_xalign(0)
        root.append(note)
        self.status = Gtk.Label(label="Choose a software source to get started.")
        self.status.set_xalign(0); self.status.set_wrap(True)
        root.append(self.status)
        self.window.set_child(root)
        self.window.present()

    def open_catalog(self, *_):
        if shutil.which("gnome-software"):
            subprocess.Popen(["gnome-software"], start_new_session=True)
        else:
            self.status.set_text("GNOME Software is not installed in this image.")

    def enable_flathub(self, *_):
        if not shutil.which("flatpak") or not shutil.which("foot"):
            self.status.set_text("Flatpak and Zenova Terminal are required to enable this optional catalogue.")
            return
        dialog = Gtk.MessageDialog(transient_for=self.window, modal=True,
            message_type=Gtk.MessageType.WARNING, buttons=Gtk.ButtonsType.CANCEL,
            text="Enable the Flathub software source?")
        dialog.set_secondary_text("Flathub is a third-party app repository. This adds its official remote for your user only. Review the source and its applications before installing anything.")
        dialog.add_button("Enable Flathub", Gtk.ResponseType.ACCEPT)
        def response(widget, result):
            widget.destroy()
            if result == Gtk.ResponseType.ACCEPT:
                command = f"flatpak remote-add --user --if-not-exists flathub {FLATHUB}"
                subprocess.Popen(["foot", "-e", "sh", "-lc", command], start_new_session=True)
                self.status.set_text("Review the terminal output. Once the remote is added, reopen the software catalogue.")
        dialog.connect("response", response)
        dialog.present()

if __name__ == "__main__":
    raise SystemExit(AppStore().run())

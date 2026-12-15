#!/usr/bin/python3
"""Zenova Software Installer for locally downloaded Debian packages."""
import subprocess
import threading
from pathlib import Path
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib

class SoftwareInstaller(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="name.zenova.SoftwareInstaller")
        self.window = None
        self.status = None

    def do_activate(self):
        if self.window:
            self.window.present()
            return
        self.window = Gtk.ApplicationWindow(application=self, title="Zenova Software Installer")
        self.window.set_default_size(620, 380)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        box.set_margin_top(28); box.set_margin_bottom(26)
        box.set_margin_start(28); box.set_margin_end(28)
        title = Gtk.Label(label="Install a Debian application")
        title.add_css_class("title-1"); title.set_xalign(0)
        box.append(title)
        note = Gtk.Label(label="Choose a trusted .deb package. Zenova will inspect its metadata and ask you to confirm before requesting administrator authentication.")
        note.set_wrap(True); note.set_xalign(0)
        box.append(note)
        choose = Gtk.Button(label="Choose .deb package…")
        choose.add_css_class("suggested-action"); choose.set_halign(Gtk.Align.START)
        choose.connect("clicked", self.choose_package)
        box.append(choose)
        self.status = Gtk.Label(label="No package selected.")
        self.status.set_xalign(0); self.status.set_wrap(True)
        box.append(self.status)
        self.window.set_child(box)
        self.window.present()

    def choose_package(self, *_):
        dialog = Gtk.FileChooserNative.new("Select Debian package", self.window,
            Gtk.FileChooserAction.OPEN, "Inspect package", "Cancel")
        filt = Gtk.FileFilter()
        filt.set_name("Debian packages (*.deb)")
        filt.add_pattern("*.deb")
        dialog.add_filter(filt)
        dialog.connect("response", self.package_selected)
        dialog.show()

    def package_selected(self, dialog, response):
        if response != Gtk.ResponseType.ACCEPT:
            dialog.destroy()
            return
        file = dialog.get_file()
        path = file.get_path() if file else None
        dialog.destroy()
        if not path:
            return
        package = Path(path)
        if not package.is_file() or package.suffix.lower() != ".deb":
            self.status.set_text("Please choose a local .deb file.")
            return
        try:
            inspect = subprocess.run(["dpkg-deb", "--field", str(package), "Package", "Version", "Architecture"],
                                     capture_output=True, text=True, timeout=15, check=False)
            if inspect.returncode:
                self.status.set_text("This file is not a valid Debian package: " + inspect.stderr.strip())
                return
            details = inspect.stdout.strip()
            confirm = Gtk.MessageDialog(transient_for=self.window, modal=True,
                message_type=Gtk.MessageType.WARNING, buttons=Gtk.ButtonsType.CANCEL,
                text="Install this software?")
            confirm.set_secondary_text(
                details + "\n\nOnly install packages from sources you trust. Installation can modify system files. "
                "Administrator authentication will be required.")
            confirm.add_button("Install", Gtk.ResponseType.ACCEPT)
            confirm.connect("response", self.confirm_install, str(package))
            confirm.present()
        except (OSError, subprocess.TimeoutExpired) as error:
            self.status.set_text(f"Could not inspect package: {error}")

    def confirm_install(self, dialog, response, path):
        dialog.destroy()
        if response != Gtk.ResponseType.ACCEPT:
            self.status.set_text("Installation cancelled.")
            return
        self.status.set_text("Installation is running. Complete administrator authentication if prompted.")
        threading.Thread(target=self.install_worker, args=(path,), daemon=True).start()

    def install_worker(self, path):
        try:
            result = subprocess.run(["pkexec", "apt-get", "install", "-y", path],
                capture_output=True, text=True, timeout=1800, check=False)
            if result.returncode == 0:
                message = "Package installation completed."
            else:
                message = "Installation failed or was cancelled. " + (result.stderr or result.stdout)[-1800:]
        except (OSError, subprocess.TimeoutExpired) as error:
            message = f"Could not complete installation: {error}"
        GLib.idle_add(self.status.set_text, message)

if __name__ == "__main__":
    raise SystemExit(SoftwareInstaller().run())

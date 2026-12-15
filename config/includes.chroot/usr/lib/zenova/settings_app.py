#!/usr/bin/python3
"""Zenova Settings hub for desktop, display, audio, network and device settings."""
import shutil
import subprocess
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

class SettingsHub(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="name.zenova.Settings")
        self.window = None
        self.status = None

    def do_activate(self):
        if self.window:
            self.window.present()
            return
        self.window = Gtk.ApplicationWindow(application=self, title="Zenova Settings")
        self.window.set_default_size(760, 620)
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        root.set_margin_top(24); root.set_margin_bottom(24)
        root.set_margin_start(26); root.set_margin_end(26)
        title = Gtk.Label(label="Settings")
        title.add_css_class("title-1"); title.set_xalign(0)
        root.append(title)
        intro = Gtk.Label(label="Configure your desktop and connected devices. Some settings open the mature system utility that manages the underlying hardware.")
        intro.set_wrap(True); intro.set_xalign(0)
        root.append(intro)
        grid = Gtk.Grid(column_spacing=12, row_spacing=12)
        grid.set_column_homogeneous(True)
        options = [
            ("Appearance & Dock", ["python3", "/usr/lib/zenova/control_center.py"]),
            ("Display & Monitors", ["wdisplays"]),
            ("Sound & Microphone", ["pavucontrol"]),
            ("Network & Wi-Fi", ["nm-connection-editor"]),
            ("Bluetooth Devices", ["blueman-manager"]),
            ("Power & Battery", ["python3", "/usr/lib/zenova/control_center.py"]),
            ("Hardware Details", ["python3", "/usr/lib/zenova/hardware_manager.py"]),
            ("Security & Privacy", ["python3", "/usr/lib/zenova/security_center.py"]),
            ("Software Updates", ["python3", "/usr/lib/zenova/update_manager.py"]),
        ]
        for index, (label, command) in enumerate(options):
            button = Gtk.Button(label=label)
            button.set_hexpand(True); button.set_vexpand(True)
            button.set_size_request(220, 74)
            button.connect("clicked", self.launch, command)
            grid.attach(button, index % 3, index // 3, 1, 1)
        root.append(grid)
        self.status = Gtk.Label(label="Settings are applied by the relevant system component.")
        self.status.set_xalign(0); self.status.set_wrap(True)
        root.append(self.status)
        self.window.set_child(root)
        self.window.present()

    def launch(self, _button, command):
        if not shutil.which(command[0]):
            self.status.set_text(f"Required utility is not installed: {command[0]}")
            return
        try:
            subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        except OSError as error:
            self.status.set_text(f"Could not open settings: {error}")

if __name__ == "__main__":
    raise SystemExit(SettingsHub().run())

#!/usr/bin/python3
"""Zenova Hardware Manager: inspect devices and produce a compatibility report."""
import subprocess
from pathlib import Path
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib

REPORTER = "/usr/lib/zenova/zenova-hardware-compat.py"

class HardwareManager(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="name.zenova.HardwareManager")
        self.window = None
        self.view = None
        self.status = None

    def do_activate(self):
        if self.window:
            self.window.present()
            return
        self.window = Gtk.ApplicationWindow(application=self, title="Zenova Hardware Manager")
        self.window.set_default_size(780, 620)
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        root.set_margin_top(22); root.set_margin_bottom(22)
        root.set_margin_start(24); root.set_margin_end(24)
        title = Gtk.Label(label="Hardware Manager")
        title.add_css_class("title-1"); title.set_xalign(0)
        root.append(title)
        intro = Gtk.Label(label="Inspect your laptop's hardware, kernel drivers, firmware and power capabilities. Detection is not the same as a verified compatibility test.")
        intro.set_wrap(True); intro.set_xalign(0)
        root.append(intro)
        actions = Gtk.Box(spacing=8)
        scan = Gtk.Button(label="Scan hardware")
        scan.add_css_class("suggested-action")
        scan.connect("clicked", self.scan)
        actions.append(scan)
        save = Gtk.Button(label="Save report")
        save.connect("clicked", self.save_report)
        actions.append(save)
        root.append(actions)
        self.status = Gtk.Label(label="Run a scan to inspect this computer.")
        self.status.set_xalign(0); self.status.set_wrap(True)
        root.append(self.status)
        self.view = Gtk.TextView(editable=False, monospace=True, wrap_mode=Gtk.WrapMode.WORD_CHAR)
        self.view.set_vexpand(True)
        scroll = Gtk.ScrolledWindow()
        scroll.set_vexpand(True); scroll.set_child(self.view)
        root.append(scroll)
        self.window.set_child(root)
        self.window.present()

    def scan(self, *_):
        try:
            result = subprocess.run(["python3", REPORTER, "-o", "/tmp/zenova-hardware-report.txt"],
                                    capture_output=True, text=True, timeout=30, check=False)
            if result.returncode:
                raise RuntimeError(result.stderr.strip() or "Hardware scan failed.")
            report = Path("/tmp/zenova-hardware-report.txt").read_text(encoding="utf-8")
            self.view.get_buffer().set_text(report)
            self.status.set_text("Scan complete. Review the report before sharing it.")
        except (OSError, subprocess.TimeoutExpired, RuntimeError) as error:
            self.status.set_text(f"Could not complete hardware scan: {error}")

    def save_report(self, *_):
        chooser = Gtk.FileChooserNative.new("Save hardware report", self.window,
            Gtk.FileChooserAction.SAVE, "Save", "Cancel")
        chooser.set_current_name("zenova-hardware-compatibility.txt")
        def response(dialog, result):
            if result == Gtk.ResponseType.ACCEPT:
                target = dialog.get_file()
                path = target.get_path() if target else None
                if path:
                    try:
                        text = self.view.get_buffer().get_text(
                            self.view.get_buffer().get_start_iter(),
                            self.view.get_buffer().get_end_iter(), True)
                        Path(path).write_text(text, encoding="utf-8")
                        self.status.set_text(f"Report saved to {path}. Check it for identifying hardware details before sharing.")
                    except OSError as error:
                        self.status.set_text(f"Could not save report: {error}")
            dialog.destroy()
        chooser.connect("response", response)
        chooser.show()

if __name__ == "__main__":
    raise SystemExit(HardwareManager().run())

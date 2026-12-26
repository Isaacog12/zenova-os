#!/usr/bin/python3
"""Zenova Setup: a Windows-style installer.

Install now > pick the partition (full ones included) > username and password > install.
Runs as the normal live user; privileged work is done by engine.py through `sudo -n`.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
gi.require_version("Pango", "1.0")
from gi.repository import Gdk, Gio, GLib, Gtk, Pango  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
import engine  # noqa: E402
import logic  # noqa: E402

ENGINE = str(Path(__file__).with_name("engine.py"))
COLS = (330, 110, 110, 190)

CSS = """
window { background: #0b1020; color: #e8edff; }
.title { font-size: 28px; font-weight: 700; color: #ffffff; }
.hero { font-size: 44px; font-weight: 800; color: #ffffff; }
.subtitle { color: #aab6d5; font-size: 15px; }
.muted { color: #8c99bb; }
.error { color: #ff8d8d; }
.warn { color: #ffd479; }
.colhead { color: #8c99bb; font-weight: 600; font-size: 12px; padding: 6px 10px; }
.drive { background: #16213d; color: #ffffff; font-weight: 700; padding: 8px 10px; }
.cell { padding: 9px 10px; }
.dim { color: #6f7b9d; }
list { background: #101830; border: 1px solid #293653; border-radius: 10px; }
row:selected { background: #3b4fb0; }
row.nopick:selected { background: #5a2f3a; }
button.primary { background: #5b4bd6; color: #ffffff; border-radius: 9px; padding: 10px 24px; font-weight: 600; }
button.primary:disabled { background: #2b3358; color: #7f8bb0; }
button.danger { background: #b3382c; color: #ffffff; border-radius: 9px; padding: 10px 24px; font-weight: 600; }
button.danger:disabled { background: #3a2b33; color: #8a7b84; }
button.plain { background: #1c2745; color: #dce4ff; border-radius: 9px; padding: 10px 18px; }
entry, passwordentry { background: #0f172b; color: #ffffff; border: 1px solid #34436a; border-radius: 8px; padding: 9px; }
progressbar trough { background: #1c2745; min-height: 10px; border-radius: 6px; }
progressbar progress { background: #7b6cf6; min-height: 10px; border-radius: 6px; }
textview, textview text { background: #0f172b; color: #cbd5f5; font-family: monospace; font-size: 12px; }
"""


def lbl(text="", css="", wrap=True, xalign=0.0):
    w = Gtk.Label(label=text)
    w.set_wrap(wrap)
    w.set_xalign(xalign)
    for c in css.split():
        w.add_css_class(c)
    return w


def btn(text, css="plain", cb=None):
    b = Gtk.Button(label=text)
    for c in css.split():
        b.add_css_class(c)
    if cb:
        b.connect("clicked", cb)
    return b


class Setup(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="name.zenova.Setup", flags=Gio.ApplicationFlags.NON_UNIQUE)
        self.inv = None
        self.sel = None          # (drive, item)
        self.installing = False
        self.log_lines: list[str] = []

    # ------------------------------------------------------------ plumbing
    def do_activate(self):
        prov = Gtk.CssProvider()
        try:
            prov.load_from_string(CSS)
        except AttributeError:
            prov.load_from_data(CSS.encode())
        disp = Gdk.Display.get_default()
        if disp:
            Gtk.StyleContext.add_provider_for_display(disp, prov, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
        s = Gtk.Settings.get_default()
        if s:
            s.set_property("gtk-application-prefer-dark-theme", True)
        self.win = Gtk.ApplicationWindow(application=self, title="Zenova Setup")
        self.win.set_default_size(1000, 680)
        self.win.set_size_request(860, 600)
        self.win.connect("close-request", lambda *_: self.installing)
        self.stack = Gtk.Stack()
        self.win.set_child(self.stack)
        for name, build in (("start", self.page_start), ("where", self.page_where), ("account", self.page_account),
                            ("confirm", self.page_confirm), ("progress", self.page_progress),
                            ("done", self.page_done), ("failed", self.page_failed)):
            self.stack.add_named(build(), name)
        self.stack.set_visible_child_name("start")
        self.win.present()

    def page(self, title, subtitle=None, hero=False):
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        outer.set_halign(Gtk.Align.CENTER)
        outer.set_valign(Gtk.Align.CENTER)
        outer.set_margin_top(24)
        outer.set_margin_bottom(24)
        outer.set_margin_start(24)
        outer.set_margin_end(24)
        outer.append(lbl(title, "hero" if hero else "title"))
        if subtitle:
            sub = lbl(subtitle, "subtitle")
            sub.set_margin_top(8)
            outer.append(sub)
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        body.set_margin_top(20)
        outer.append(body)
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        bar.set_margin_top(22)
        bar.set_halign(Gtk.Align.END)
        outer.append(bar)
        return outer, body, bar

    def go(self, name):
        self.stack.set_visible_child_name(name)

    def sudo_engine(self, *args):
        return ["sudo", "-n", sys.executable, ENGINE, *args]

    # ------------------------------------------------------------ pages
    def page_start(self):
        o, body, bar = self.page("Zenova", "Setup")
        body.set_halign(Gtk.Align.CENTER)
        b = btn("Install now", "primary", lambda *_: self.open_where())
        b.set_margin_top(30)
        b.set_halign(Gtk.Align.CENTER)
        body.append(b)
        self.start_note = lbl("", "warn", xalign=0.5)
        body.append(self.start_note)
        return o

    def page_where(self):
        o, body, bar = self.page("Where do you want to install Zenova?")
        head = Gtk.Box(spacing=0)
        for text, w in zip(("Name", "Total size", "Free space", "Type"), COLS):
            h = lbl(text, "colhead")
            h.set_size_request(w, -1)
            head.append(h)
        body.append(head)
        self.listbox = Gtk.ListBox()
        self.listbox.set_selection_mode(Gtk.SelectionMode.SINGLE)
        self.listbox.connect("row-selected", self.on_row)
        sw = Gtk.ScrolledWindow()
        sw.set_min_content_height(300)
        sw.set_min_content_width(760)
        sw.set_child(self.listbox)
        body.append(sw)
        self.where_info = lbl("", "muted")
        self.where_info.set_size_request(760, 52)
        body.append(self.where_info)
        self.reading = lbl("", "muted")
        body.append(self.reading)
        bar.append(btn("Refresh", "plain", lambda *_: self.refresh()))
        bar.append(btn("Back", "plain", lambda *_: self.go("start")))
        self.where_next = btn("Next", "primary", lambda *_: self.go("account"))
        self.where_next.set_sensitive(False)
        bar.append(self.where_next)
        return o

    def page_account(self):
        o, body, bar = self.page("Create your account", "This is how you will sign in to Zenova.")
        body.set_size_request(460, -1)
        self.user_entry = Gtk.Entry()
        self.user_entry.set_max_length(32)
        self.pass_entry = Gtk.PasswordEntry()
        self.pass_entry.set_show_peek_icon(True)
        body.append(lbl("Username", "muted"))
        body.append(self.user_entry)
        body.append(lbl("Password", "muted"))
        body.append(self.pass_entry)
        self.acc_err = lbl("", "error")
        body.append(self.acc_err)
        for e in (self.user_entry, self.pass_entry):
            e.connect("changed", lambda *_: self.check_account())
        bar.append(btn("Back", "plain", lambda *_: self.go("where")))
        self.acc_next = btn("Next", "primary", lambda *_: self.open_confirm())
        self.acc_next.set_sensitive(False)
        bar.append(self.acc_next)
        return o

    def page_confirm(self):
        o, body, bar = self.page("Ready to install")
        body.set_size_request(620, -1)
        self.confirm_text = lbl("", "subtitle")
        body.append(self.confirm_text)
        self.confirm_check = Gtk.CheckButton()
        self.confirm_check.connect("toggled", lambda *_: self.go_btn.set_sensitive(self.confirm_check.get_active()))
        body.append(self.confirm_check)
        bar.append(btn("Back", "plain", lambda *_: self.go("account")))
        self.go_btn = btn("Install", "primary", lambda *_: self.begin_install())
        bar.append(self.go_btn)
        return o

    def page_progress(self):
        o, body, bar = self.page("Installing Zenova", "Keep this computer plugged in. Do not remove the USB drive.")
        body.set_size_request(620, -1)
        self.bar = Gtk.ProgressBar()
        body.append(self.bar)
        self.step_lbl = lbl("Starting…", "muted")
        body.append(self.step_lbl)
        exp = Gtk.Expander(label="Details")
        sw = Gtk.ScrolledWindow()
        sw.set_min_content_height(160)
        self.log_view = Gtk.TextView()
        self.log_view.set_editable(False)
        sw.set_child(self.log_view)
        exp.set_child(sw)
        body.append(exp)
        return o

    def page_done(self):
        o, body, bar = self.page("Zenova is installed", "Remove the USB drive, then restart.")
        bar.append(btn("Restart now", "primary", lambda *_: subprocess.Popen(["sudo", "-n", "systemctl", "reboot"])))
        return o

    def page_failed(self):
        o, body, bar = self.page("Installation did not finish")
        body.set_size_request(620, -1)
        self.fail_lbl = lbl("", "error")
        body.append(self.fail_lbl)
        body.append(lbl("The partition you chose may already have been formatted. Nothing else was changed.", "muted"))
        exp = Gtk.Expander(label="Details")
        sw = Gtk.ScrolledWindow()
        sw.set_min_content_height(150)
        self.fail_log = Gtk.TextView()
        self.fail_log.set_editable(False)
        sw.set_child(self.fail_log)
        exp.set_child(sw)
        body.append(exp)
        bar.append(btn("Try again", "plain", lambda *_: self.open_where()))
        bar.append(btn("Quit", "plain", lambda *_: self.quit()))
        return o

    # ------------------------------------------------------------ choose partition
    def open_where(self):
        self.go("where")
        self.refresh()

    def refresh(self):
        self.reading.set_text("Reading your drives…")
        self.where_next.set_sensitive(False)
        self.sel = None
        threading.Thread(target=self._read_inventory, daemon=True).start()

    def _read_inventory(self):
        try:
            p = subprocess.run(self.sudo_engine("inventory", "--compact"), capture_output=True, text=True, timeout=180)
            if p.returncode != 0:
                raise RuntimeError((p.stderr or p.stdout).strip()[-300:] or "could not read the drives")
            inv = json.loads(p.stdout)
            GLib.idle_add(self.fill_list, inv, None)
        except Exception as e:  # noqa: BLE001
            GLib.idle_add(self.fill_list, None, str(e))

    def clear_list(self):
        try:
            self.listbox.remove_all()
        except AttributeError:
            while (r := self.listbox.get_row_at_index(0)) is not None:
                self.listbox.remove(r)

    def fill_list(self, inv, err):
        self.clear_list()
        if err:
            self.reading.set_text("Could not read the drives: " + err)
            return False
        self.inv = inv
        self.reading.set_text("" if inv["drives"] else "No drives were found.")
        if inv["ram"] and inv["ram"] < 2 * 1024**3:
            self.reading.set_text("This computer has less than 2 GB of memory. Zenova may run slowly.")
        for d in inv["drives"]:
            row = Gtk.ListBoxRow()
            row.set_selectable(False)
            row.set_activatable(False)
            row.set_child(lbl(logic.drive_title(d), "drive"))
            self.listbox.append(row)
            for it in d["items"]:
                row = Gtk.ListBoxRow()
                row.zdata = (d, it)
                box = Gtk.Box(spacing=0)
                for text, w in zip(logic.item_columns(it), COLS):
                    c = lbl(text, "cell" + ("" if it["eligible"] else " dim"), wrap=False)
                    c.set_size_request(w, -1)
                    c.set_ellipsize(Pango.EllipsizeMode.END)
                    box.append(c)
                row.set_child(box)
                if not it["eligible"]:
                    row.add_css_class("nopick")
                self.listbox.append(row)
        self.where_info.set_text("Select the partition to install on. Partitions that are full are listed too.")
        return False

    def on_row(self, _lb, row):
        if row is None or not hasattr(row, "zdata"):
            self.sel = None
            self.where_next.set_sensitive(False)
            return
        d, it = row.zdata
        self.sel = (d, it)
        if it["eligible"]:
            self.where_info.set_text(logic.selection_summary(d, it))
        else:
            self.where_info.set_text("Can't install here: " + it["reason"])
        self.where_next.set_sensitive(bool(it["eligible"]))

    # ------------------------------------------------------------ account / confirm
    def check_account(self):
        u, p = self.user_entry.get_text(), self.pass_entry.get_text()
        err = (logic.validate_username(u) if u else None) or (logic.validate_password(p) if p else None)
        self.acc_err.set_text(err or "")
        self.acc_next.set_sensitive(bool(u and p) and err is None)

    def open_confirm(self):
        d, it = self.sel
        self.confirm_text.set_text(logic.selection_summary(d, it))
        destructive = it["kind"] == "partition"
        self.confirm_check.set_visible(destructive)
        self.confirm_check.set_active(False)
        if destructive:
            self.confirm_check.set_label("I understand that everything on this partition will be deleted.")
        self.go_btn.set_label("Format and install" if destructive else "Install")
        for c in ("danger", "primary"):
            self.go_btn.remove_css_class(c)
        self.go_btn.add_css_class("danger" if destructive else "primary")
        self.go_btn.set_sensitive(not destructive)
        self.go("confirm")

    # ------------------------------------------------------------ install
    def begin_install(self):
        d, it = self.sel
        ident = it["node"] if it["kind"] == "partition" else it["disk"]
        phrase = engine.phrase_for(it["kind"], ident)
        runtime = os.environ.get("XDG_RUNTIME_DIR") or tempfile.gettempdir()
        fd, pf = tempfile.mkstemp(prefix="zenova-pw-", dir=runtime)
        os.write(fd, (self.pass_entry.get_text() + "\n").encode())
        os.close(fd)
        os.chmod(pf, 0o600)
        args = logic.engine_args(it, self.user_entry.get_text(), pf, phrase, logic.default_timezone())
        self.installing = True
        self.log_lines = []
        self.bar.set_fraction(0)
        self.go("progress")
        threading.Thread(target=self.worker, args=(self.sudo_engine(*args), pf), daemon=True).start()

    def worker(self, cmd, pf):
        rc = 1
        try:
            p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
            for line in p.stdout:
                prog = logic.parse_progress(line)
                if prog:
                    GLib.idle_add(self.on_progress, *prog)
                else:
                    self.log_lines.append(line.rstrip())
                    GLib.idle_add(self.on_log, line)
            rc = p.wait()
        except Exception as e:  # noqa: BLE001
            self.log_lines.append(f"could not start the installer: {e}")
        finally:
            try:
                os.unlink(pf)
            except OSError:
                pass
        GLib.idle_add(self.on_done, rc)

    def on_progress(self, pct, text):
        self.bar.set_fraction(pct / 100)
        self.step_lbl.set_text(text)
        return False

    def on_log(self, line):
        buf = self.log_view.get_buffer()
        buf.insert(buf.get_end_iter(), line)
        return False

    def on_done(self, rc):
        self.installing = False
        if rc == 0:
            self.go("done")
        else:
            text = "\n".join(self.log_lines)
            self.fail_lbl.set_text(logic.friendly_error(text))
            self.fail_log.get_buffer().set_text(text[-6000:])
            self.go("failed")
        return False


def main():
    if os.geteuid() == 0:
        print("Run Zenova Setup as the normal user; it asks for administrator access itself.", file=sys.stderr)
    if subprocess.run(["sudo", "-n", "true"], capture_output=True).returncode != 0:
        print("Administrator access is not available in this session.", file=sys.stderr)
    return Setup().run(None)


if __name__ == "__main__":
    raise SystemExit(main())

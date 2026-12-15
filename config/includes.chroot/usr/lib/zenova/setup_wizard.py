#!/usr/bin/python3
"""Zenova guided first-install setup preview (no system changes are executed)."""
from __future__ import annotations

import json
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

from installer_setup import (
    SetupError, available_timezones, build_setup_summary, detect_hardware, detect_network,
)

PAGES = ("account", "timezone", "network", "hardware", "summary")


class SetupWizard(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="name.zenova.SetupWizard")
        self.page_index = 0
        self.summary = None
        self.window = None
        self.timezones = []

    def do_activate(self):
        self.window = Gtk.ApplicationWindow(application=self, title="Zenova Setup")
        self.window.set_default_size(820, 680)
        self.window.set_resizable(True)
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        outer.set_margin_top(24); outer.set_margin_bottom(22)
        outer.set_margin_start(28); outer.set_margin_end(28)

        heading = Gtk.Label(label="Welcome to Zenova")
        heading.add_css_class("title-1"); heading.set_xalign(0)
        outer.append(heading)
        self.progress = Gtk.Label(label="Step 1 of 5 · User account")
        self.progress.set_xalign(0)
        outer.append(self.progress)

        self.stack = Gtk.Stack()
        self.stack.set_transition_type(Gtk.StackTransitionType.SLIDE_LEFT_RIGHT)
        self.stack.set_transition_duration(180)
        self.stack.set_vexpand(True)
        outer.append(self.stack)

        self._build_account_page()
        self._build_timezone_page()
        self._build_network_page()
        self._build_hardware_page()
        self._build_summary_page()

        controls = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.back_button = Gtk.Button(label="Back")
        self.back_button.connect("clicked", self.go_back)
        controls.append(self.back_button)
        spacer = Gtk.Box()
        spacer.set_hexpand(True)
        controls.append(spacer)
        self.next_button = Gtk.Button(label="Continue")
        self.next_button.add_css_class("suggested-action")
        self.next_button.connect("clicked", self.go_next)
        controls.append(self.next_button)
        outer.append(controls)

        self.status = Gtk.Label(label="Your password is used only during this session and is never written to the setup summary.")
        self.status.set_xalign(0); self.status.set_wrap(True)
        outer.append(self.status)

        self.window.set_child(outer)
        self.window.present()
        self._refresh_network()
        self._refresh_hardware()
        self._show_page()

    def _page(self, title, description):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        label = Gtk.Label(label=title)
        label.add_css_class("title-2"); label.set_xalign(0)
        box.append(label)
        note = Gtk.Label(label=description)
        note.set_wrap(True); note.set_xalign(0)
        box.append(note)
        return box

    def _build_account_page(self):
        page = self._page("Create your account", "This will become your main account on the installed Zenova system.")
        self.full_name = Gtk.Entry(placeholder_text="Full name")
        self.username = Gtk.Entry(placeholder_text="Username (for example, tife)")
        self.password = Gtk.Entry(placeholder_text="Password")
        self.password.set_visibility(False)
        self.password.set_input_purpose(Gtk.InputPurpose.PASSWORD)
        self.confirm = Gtk.Entry(placeholder_text="Confirm password")
        self.confirm.set_visibility(False)
        self.confirm.set_input_purpose(Gtk.InputPurpose.PASSWORD)
        for widget in (self.full_name, self.username, self.password, self.confirm):
            page.append(widget)
        hint = Gtk.Label(label="Use at least 10 characters. Your password will not be saved in this preview.")
        hint.set_xalign(0); hint.set_wrap(True)
        page.append(hint)
        self.stack.add_named(page, "account")

    def _build_timezone_page(self):
        page = self._page("Choose your time zone", "The selected time zone will be applied to the installed system when the real installer is available.")
        self.timezones = available_timezones()
        self.timezone_select = Gtk.DropDown.new_from_strings(self.timezones or ["No time zones detected"])
        if "Africa/Lagos" in self.timezones:
            self.timezone_select.set_selected(self.timezones.index("Africa/Lagos"))
        page.append(self.timezone_select)
        self.stack.add_named(page, "timezone")

    def _build_network_page(self):
        page = self._page("Network setup", "Check whether Wi-Fi or wired networking is available. This preview detects connections but does not change network settings.")
        self.network_status = Gtk.Label(label="Checking network devices…")
        self.network_status.set_xalign(0); self.network_status.set_wrap(True)
        page.append(self.network_status)
        refresh = Gtk.Button(label="Refresh network status")
        refresh.set_halign(Gtk.Align.START)
        refresh.connect("clicked", lambda *_: self._refresh_network())
        page.append(refresh)
        self.stack.add_named(page, "network")

    def _build_hardware_page(self):
        page = self._page("Hardware detection", "Zenova checks the hardware it can see so compatibility issues can be identified before installation.")
        refresh = Gtk.Button(label="Scan hardware again")
        refresh.set_halign(Gtk.Align.START)
        refresh.connect("clicked", lambda *_: self._refresh_hardware())
        page.append(refresh)
        self.hardware_view = Gtk.TextView(editable=False, monospace=True, wrap_mode=Gtk.WrapMode.WORD_CHAR)
        self.hardware_view.set_vexpand(True)
        scroller = Gtk.ScrolledWindow()
        scroller.set_vexpand(True); scroller.set_child(self.hardware_view)
        page.append(scroller)
        self.stack.add_named(page, "hardware")

    def _build_summary_page(self):
        page = self._page("Review your setup", "Check the details before continuing. This development build only prepares a preview; it does not install or change your computer.")
        self.summary_view = Gtk.TextView(editable=False, monospace=True, wrap_mode=Gtk.WrapMode.WORD_CHAR)
        self.summary_view.set_vexpand(True)
        scroller = Gtk.ScrolledWindow()
        scroller.set_vexpand(True); scroller.set_child(self.summary_view)
        page.append(scroller)
        self.confirm_button = Gtk.Button(label="Prepare setup summary")
        self.confirm_button.set_halign(Gtk.Align.START)
        self.confirm_button.add_css_class("suggested-action")
        self.confirm_button.connect("clicked", self.prepare_summary)
        page.append(self.confirm_button)
        warning = Gtk.Label(label="PREVIEW ONLY — no user is created, no password is applied, no network is connected, and no disk is modified.")
        warning.set_wrap(True); warning.set_xalign(0); warning.add_css_class("error")
        page.append(warning)
        self.stack.add_named(page, "summary")

    def _refresh_network(self):
        try:
            self.network = detect_network()
            devices = self.network.get("devices", [])
            lines = [f"Network manager: {self.network.get('manager', 'unknown')}",
                     f"Connected: {'Yes' if self.network.get('connected') else 'No'}"]
            lines.extend(f"{d.get('device')} · {d.get('type')} · {d.get('state')} · {d.get('connection')}" for d in devices)
            if not devices:
                lines.append("No NetworkManager devices were reported.")
            self.network_status.set_text("\n".join(lines))
        except Exception as error:
            self.network = {"connected": False, "error": str(error)}
            self.network_status.set_text(f"Network detection failed: {error}")

    def _refresh_hardware(self):
        try:
            self.hardware = detect_hardware()
            self.hardware_view.get_buffer().set_text(json.dumps(self.hardware, indent=2))
        except Exception as error:
            self.hardware = {"error": str(error)}
            self.hardware_view.get_buffer().set_text(str(error))

    def _show_page(self):
        name = PAGES[self.page_index]
        self.stack.set_visible_child_name(name)
        labels = ("User account", "Time zone", "Network", "Hardware", "Final summary")
        self.progress.set_text(f"Step {self.page_index + 1} of 5 · {labels[self.page_index]}")
        self.back_button.set_sensitive(self.page_index > 0)
        self.next_button.set_visible(self.page_index < len(PAGES) - 1)
        self.next_button.set_label("Review setup" if self.page_index == len(PAGES) - 2 else "Continue")

    def go_back(self, *_):
        self.page_index = max(0, self.page_index - 1)
        self._show_page()

    def go_next(self, *_):
        try:
            if self.page_index == 0:
                from installer_setup import validate_account
                validate_account(self.full_name.get_text(), self.username.get_text(),
                                  self.password.get_text(), self.confirm.get_text())
            elif self.page_index == 1:
                selected = self.timezone_select.get_selected()
                if selected >= len(self.timezones):
                    raise SetupError("Select an available time zone.")
            elif self.page_index == 3:
                if not self.prepare_summary():
                    return
            self.page_index = min(len(PAGES) - 1, self.page_index + 1)
            self._show_page()
            self.status.set_text("Setup information is ready for review. No system changes have been made.")
        except SetupError as error:
            self.status.set_text(str(error))

    def prepare_summary(self, *_):
        try:
            zone_index = self.timezone_select.get_selected()
            timezone = self.timezones[zone_index]
            self.summary = build_setup_summary(
                full_name=self.full_name.get_text(),
                username=self.username.get_text(),
                password=self.password.get_text(),
                confirmation=self.confirm.get_text(),
                timezone=timezone,
                network=self.network,
                hardware=self.hardware,
            )
            self.summary_view.get_buffer().set_text(json.dumps(self.summary, indent=2))
            self.status.set_text("Summary prepared. The password is excluded and no installation actions have run.")
            return True
        except (SetupError, IndexError) as error:
            self.status.set_text(str(error))
            return False


if __name__ == "__main__":
    raise SystemExit(SetupWizard().run())

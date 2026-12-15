from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]


class SecurityConfigTests(unittest.TestCase):
    def read(self, path):
        return (ROOT / path).read_text()

    def test_audit_rules_watch_security_sensitive_files(self):
        rules = self.read("config/includes.chroot/etc/audit/rules.d/zenova.rules")
        for key in ("identity", "privilege", "software_sources", "software_trust", "package_changes"):
            self.assertIn(key, rules)
        self.assertIn("/etc/sudoers.d/", rules)
        self.assertIn("/etc/apt/apt.conf.d/", rules)

    def test_audit_logs_are_root_owned_and_rotated(self):
        config = self.read("config/includes.chroot/etc/audit/auditd.conf")
        self.assertIn("log_group = root", config)
        self.assertIn("write_logs = yes", config)
        self.assertIn("max_log_file_action = ROTATE", config)

    def test_usbguard_is_installed_but_not_enabled_by_default(self):
        packages = self.read("config/package-lists/zenova-base.list.chroot").splitlines()
        self.assertIn("usbguard", packages)
        hook = self.read("config/hooks/normal/010-enable-greetd.hook.chroot")
        self.assertIn("systemctl disable usbguard.service", hook)
        self.assertNotIn("systemctl enable usbguard.service", hook)

    def test_auditd_is_enabled_at_image_build(self):
        packages = self.read("config/package-lists/zenova-base.list.chroot").splitlines()
        self.assertIn("auditd", packages)
        hook = self.read("config/hooks/normal/010-enable-greetd.hook.chroot")
        self.assertIn("systemctl enable auditd.service", hook)

    def test_live_session_does_not_ship_a_shared_default_password(self):
        script = self.read("config/includes.chroot/usr/lib/zenova/set-live-password.sh")
        service = self.read("config/includes.chroot/etc/systemd/system/zenova-live-password.service")
        greeter = self.read("config/includes.chroot/usr/bin/zenova-live-greeter")
        self.assertIn("od -An -N24 -tx1 /dev/urandom", script)
        self.assertIn("chpasswd --crypt-method YESCRYPT", script)
        self.assertIn("ConditionKernelCommandLine=boot=live", service)
        self.assertIn("After=live-config.service", service)
        self.assertIn("Before=greetd.service", service)
        self.assertIn("Temporary live password:", greeter)
        self.assertNotIn("password=live", script)

    def test_base_image_does_not_ship_remote_access_servers(self):
        packages = self.read("config/package-lists/zenova-base.list.chroot").splitlines()
        forbidden = {"openssh-server", "telnetd", "vsftpd", "proftpd-basic", "xrdp", "cockpit"}
        self.assertTrue(forbidden.isdisjoint(set(packages)))

    def test_runtime_attack_surface_audit_is_present(self):
        script = self.read("scripts/audit-attack-surface.sh")
        self.assertIn("firewalld", script)
        self.assertIn("auditd", script)
        self.assertIn("ss -lntup", script)
        self.assertIn("--strict", script)
        self.assertIn("aa-enabled >/dev/null 2>&1", script)
        self.assertIn("unexpected_tcp", script)
        self.assertIn("ss -H -lnt", script)

    def test_update_notifications_are_read_only(self):
        script = self.read("config/includes.chroot/usr/bin/zenova-update-notify")
        self.assertIn("apt-get -s upgrade", script)
        self.assertIn("notify-send", script)
        self.assertNotIn("apt-get upgrade -y", script)
        self.assertNotIn("pkexec", script)

    def test_update_installation_rechecks_reviewed_plan(self):
        source = self.read("config/includes.chroot/usr/lib/zenova/update_manager.py")
        self.assertIn("self.reviewed_updates = list(lines)", source)
        self.assertIn("if current != self.reviewed_updates:", source)
        self.assertIn("self._show_plan_changed", source)

    def test_windows_apps_fail_closed_without_isolation_and_use_bubblewrap(self):
        helper = self.read("config/includes.chroot/usr/bin/zenova-windows-app")
        self.assertIn("bwrap", helper)
        self.assertIn("--unshare-net", helper)
        self.assertIn("--tmpfs /home", helper)
        self.assertIn('--bind "$WINEPREFIX" "$WINEPREFIX"', helper)
        winetricks = self.read("config/includes.chroot/usr/bin/zenova-winetricks")
        self.assertIn("disabled until a sandboxed workflow is implemented", winetricks)

    def test_security_center_reports_usb_and_flatpak_permissions(self):
        source = self.read("config/includes.chroot/usr/lib/zenova/security_center.py")
        self.assertIn('("USB device control"', source)
        self.assertIn('flatpak", "info", "--show-permissions"', source)
        self.assertIn('"Security audit logging"', source)
        self.assertIn('"Attack surface"', source)
        self.assertIn('"Disk encryption and TPM"', source)
        self.assertIn('"Runtime kernel protections"', source)
        self.assertIn('"Application isolation"', source)
        self.assertIn('"Emergency response"', source)

    def test_incident_response_procedures_exist(self):
        guide = self.read("docs/SECURITY-INCIDENT-RESPONSE.md")
        source = self.read("config/includes.chroot/usr/lib/zenova/security_center.py")
        self.assertIn("Suspected malware or account compromise", guide)
        self.assertIn("Failed update", guide)
        self.assertIn("Bootloader or startup failure", guide)
        self.assertIn('command("ss", "-lntup")', source)
        self.assertIn('command("lsblk", "-o", "NAME,TYPE,FSTYPE,MOUNTPOINTS")', source)


if __name__ == "__main__":
    unittest.main()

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

    def test_security_center_reports_usb_and_flatpak_permissions(self):
        source = self.read("config/includes.chroot/usr/lib/zenova/security_center.py")
        self.assertIn('("USB device control"', source)
        self.assertIn('flatpak", "info", "--show-permissions"', source)
        self.assertIn('"Security audit logging"', source)
        self.assertIn('"Attack surface"', source)
        self.assertIn('"Disk encryption and TPM"', source)
        self.assertIn('"Runtime kernel protections"', source)
        self.assertIn('command("ss", "-lntup")', source)
        self.assertIn('command("lsblk", "-o", "NAME,TYPE,FSTYPE,MOUNTPOINTS")', source)


if __name__ == "__main__":
    unittest.main()

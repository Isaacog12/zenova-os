import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
APP_DIR = ROOT / "config/includes.chroot/usr/share/applications"
LIB_DIR = ROOT / "config/includes.chroot/usr/lib/zenova"

class ApplicationEcosystemTests(unittest.TestCase):
    def test_first_party_launchers_exist(self):
        expected = [
            "zenova-app-store.desktop", "zenova-file-manager.desktop",
            "zenova-settings.desktop", "zenova-control-center.desktop",
            "zenova-update-manager.desktop", "zenova-security-center.desktop",
            "zenova-terminal.desktop", "zenova-software-installer.desktop",
            "zenova-system-monitor.desktop", "zenova-hardware-manager.desktop",
            "zenova-backup.desktop", "zenova-welcome.desktop", "zenova-share.desktop"
        ]
        for name in expected:
            with self.subTest(name=name):
                self.assertTrue((APP_DIR / name).is_file())

    def test_custom_application_modules_exist(self):
        for name in ("software_installer.py", "hardware_manager.py",
                     "backup_recovery.py", "welcome.py", "zenova-share.py", "app_store.py", "settings_app.py", "zenova-share-firewall.py",
                     "zenova-hardware-compat.py"):
            with self.subTest(name=name):
                self.assertTrue((LIB_DIR / name).is_file())

    def test_share_is_local_network_and_not_apple_airdrop_protocol(self):
        source = (LIB_DIR / "zenova-share.py").read_text()
        self.assertIn("org.localsend.localsend_app", source)
        self.assertIn("AirDrop protocol", source)
        self.assertIn("flathub", source)
        firewall = (LIB_DIR / "zenova-share-firewall.py").read_text()
        self.assertIn("source address=", firewall)
        self.assertIn("TIMEOUT = \"3600\"", firewall)
        self.assertNotIn("--add-port=53317", firewall)

    def test_local_package_installer_uses_argument_list_and_authentication(self):
        source = (LIB_DIR / "software_installer.py").read_text()
        self.assertIn('["dpkg-deb", "--field"', source)
        self.assertIn('["pkexec", "apt-get", "install", "-y", path]', source)
        self.assertIn("threading.Thread(target=self.install_worker", source)

if __name__ == "__main__":
    unittest.main()

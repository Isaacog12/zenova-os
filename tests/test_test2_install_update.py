from pathlib import Path
import ast
import unittest

ROOT = Path(__file__).resolve().parents[1]

class TestTest2InstallAndUpdateFeatures(unittest.TestCase):
    def test_calamares_is_installed_in_live_image(self):
        packages = (ROOT / "config/package-lists/zenova-desktop.list.chroot").read_text()
        self.assertIn("\ncalamares\n", "\n" + packages)
        self.assertIn("\ngrub-efi-amd64-bin\n", "\n" + packages)
        self.assertIn("\nos-prober\n", "\n" + packages)

    def test_calamares_has_manual_partitioning_and_bootloader_steps(self):
        settings = (ROOT / "config/includes.chroot/etc/calamares/settings.conf").read_text()
        partition = (ROOT / "config/includes.chroot/etc/calamares/modules/partition.conf").read_text()
        self.assertIn("      - partition", settings)
        self.assertIn("      - unpackfs", settings)
        self.assertIn("      - bootloader", settings)
        self.assertIn("allowManualPartitioning: true", partition)
        grub = (ROOT / "config/includes.chroot/etc/default/grub.d/zenova-os-prober.cfg").read_text()
        self.assertIn("GRUB_DISABLE_OS_PROBER=false", grub)

    def test_installer_launcher_uses_calamares(self):
        launcher = (ROOT / "config/includes.chroot/usr/share/applications/zenova-installer.desktop").read_text()
        self.assertIn("Exec=pkexec calamares", launcher)
        self.assertNotIn("Preview", launcher)

    def test_updater_is_valid_python_and_uses_guarded_apt(self):
        updater_path = ROOT / "config/includes.chroot/usr/lib/zenova/update_manager.py"
        source = updater_path.read_text()
        ast.parse(source)
        self.assertIn('"pkexec", "apt-get", "update"', source)
        self.assertIn('"--no-remove"', source)
        self.assertIn('"--only-upgrade"', source)
        self.assertIn("def pinned_package_specs", source)
        self.assertIn("current_plan != approved_plan", source)
        self.assertNotIn("trusted=yes", source)

    def test_updater_launcher_points_to_installed_script(self):
        launcher = (ROOT / "config/includes.chroot/usr/share/applications/zenova-update-manager.desktop").read_text()
        self.assertIn("Exec=python3 /usr/lib/zenova/update_manager.py", launcher)

if __name__ == "__main__":
    unittest.main()

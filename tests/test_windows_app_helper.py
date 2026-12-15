import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
HELPER = ROOT / "config/includes.chroot/usr/bin/zenova-windows-app"
DESKTOP = ROOT / "config/includes.chroot/usr/share/applications/zenova-windows-installer.desktop"
WINETRICKS = ROOT / "config/includes.chroot/usr/bin/zenova-winetricks"
WINETRICKS_DESKTOP = ROOT / "config/includes.chroot/usr/share/applications/zenova-winetricks.desktop"


class WindowsAppHelperTests(unittest.TestCase):
    def test_helper_has_explicit_install_and_run_paths(self):
        source = HELPER.read_text()
        self.assertIn('action="$1"', source)
        self.assertIn('*.exe|*.msi', source)
        self.assertIn('pkexec apt-get install', source)
        self.assertIn('wine msiexec /i', source)
        self.assertIn('WINEPREFIX', source)
        self.assertIn('bwrap', source)
        self.assertIn('--unshare-user', source)
        self.assertIn('--unshare-pid', source)
        self.assertIn('--unshare-net', source)

    def test_desktop_entry_launches_installed_helper_directly(self):
        source = DESKTOP.read_text()
        self.assertIn('Exec=zenova-windows-app install %f', source)
        self.assertIn('application/x-ms-dos-executable', source)
        self.assertIn('application/x-msi', source)

    def test_winetricks_remains_disabled_until_sandboxed_workflow_exists(self):
        source = WINETRICKS.read_text()
        self.assertIn('Winetricks is disabled until a sandboxed workflow is implemented.', source)
        self.assertIn('exit 1', source)
        self.assertNotIn('exec winetricks', source)
        self.assertNotIn('pkexec apt-get install', source)
        self.assertIn('Exec=bash /usr/bin/zenova-winetricks', WINETRICKS_DESKTOP.read_text())


if __name__ == "__main__":
    unittest.main()

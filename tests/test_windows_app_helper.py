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

    def test_desktop_entry_runs_script_through_bash(self):
        source = DESKTOP.read_text()
        self.assertIn('Exec=bash /usr/bin/zenova-windows-app install %f', source)
        self.assertIn('application/x-ms-dos-executable', source)
        self.assertIn('application/x-msi', source)

    def test_winetricks_uses_the_dedicated_zenova_prefix(self):
        source = WINETRICKS.read_text()
        self.assertIn('WINEPREFIX=', source)
        self.assertIn('exec winetricks', source)
        self.assertIn('pkexec apt-get install', source)
        self.assertIn('Exec=bash /usr/bin/zenova-winetricks', WINETRICKS_DESKTOP.read_text())


if __name__ == "__main__":
    unittest.main()

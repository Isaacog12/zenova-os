import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
HELPER = ROOT / "config/includes.chroot/usr/bin/zenova-windows-app"
DESKTOP = ROOT / "config/includes.chroot/usr/share/applications/zenova-windows-installer.desktop"


class WindowsAppHelperTests(unittest.TestCase):
    def test_helper_has_explicit_install_and_run_paths(self):
        source = HELPER.read_text()
        self.assertIn('action="$1"', source)
        self.assertIn('*.exe|*.msi', source)
        self.assertIn('pkexec apt-get install', source)
        self.assertIn('wine msiexec /i', source)
        self.assertIn('WINEPREFIX', source)

    def test_desktop_entry_registers_windows_installer_types(self):
        source = DESKTOP.read_text()
        self.assertIn('Exec=zenova-windows-app install %f', source)
        self.assertIn('application/x-ms-dos-executable', source)
        self.assertIn('application/x-msi', source)


if __name__ == "__main__":
    unittest.main()

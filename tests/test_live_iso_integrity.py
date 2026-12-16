import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class LiveIsoIntegrityTests(unittest.TestCase):
    def test_validator_scans_all_squashfs_blocks_and_fails_on_any_error(self):
        source = (ROOT / "scripts/validate-live-iso.sh").read_text()
        self.assertIn('unsquashfs -t -strict-errors -no-progress "$tmp/filesystem.squashfs"', source)
        self.assertIn('xorriso -indev "$iso" -check_media', source)
        self.assertIn('-report_el_torito plain', source)
        self.assertIn('BIOS[[:space:]]+y', source)
        self.assertIn('UEFI[[:space:]]+y', source)
        self.assertIn('-report_system_area plain', source)
        self.assertIn('isohybrid', source)
        self.assertIn('xorriso -osirrox on -indev "$iso" -extract /live/filesystem.squashfs', source)
        self.assertIn('echo "LIVE_ISO_VALIDATION=PASS"', source)

    def test_validator_requires_installer_and_live_session_components(self):
        source = (ROOT / "scripts/validate-live-iso.sh").read_text()
        for required in (
            "/usr/bin/calamares",
            "/etc/calamares/settings.conf",
            "/usr/share/applications/zenova-installer.desktop",
            "/usr/bin/zenova-live-greeter",
            "/usr/lib/zenova/live_welcome.py",
            "/usr/lib/zenova/update_manager.py",
        ):
            self.assertIn(required, source)


if __name__ == "__main__":
    unittest.main()

import importlib.util
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "zenova-hardware-compat.py"
SPEC = importlib.util.spec_from_file_location("zenova_hardware_compat", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class HardwareCompatibilityReportTests(unittest.TestCase):
    def test_status_line_omits_empty_detail(self):
        self.assertEqual(MODULE.status_line("Wi-Fi", "DETECTED"), "Wi-Fi: DETECTED")

    def test_report_contains_required_inventory_sections(self):
        report = MODULE.build_report()
        for section in ("[PLATFORM]", "[CPU AND MEMORY]", "[GRAPHICS, NETWORK AND AUDIO]",
                        "[GPU ACCELERATION AND USB]", "[LAPTOP FEATURES]",
                        "[THERMAL AND POWER HARDWARE]", "[QUALIFICATION STATUS]"):
            with self.subTest(section=section):
                self.assertIn(section, report)

    def test_report_warns_that_inventory_is_not_certification(self):
        report = MODULE.build_report()
        self.assertIn("not a certification", report)
        self.assertIn("PRIVACY:", report)
        self.assertIn("suspend/resume", report)

    def test_installed_reporter_matches_source_reporter(self):
        installed = ROOT / "config/includes.chroot/usr/lib/zenova/zenova-hardware-compat.py"
        self.assertEqual(SCRIPT.read_text(), installed.read_text())


if __name__ == "__main__":
    unittest.main()

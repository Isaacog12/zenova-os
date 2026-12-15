import json
import unittest
from pathlib import Path


class ZenovaWlogoutLayoutTests(unittest.TestCase):
    def test_layout_contains_all_power_actions(self):
        path = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/zenova/wlogout-layout"
        source = path.read_text(encoding="utf-8")
        decoder = json.JSONDecoder()
        index = 0
        entries = []
        while index < len(source):
            while index < len(source) and source[index].isspace():
                index += 1
            if index >= len(source):
                break
            entry, index = decoder.raw_decode(source, index)
            entries.append(entry)

        self.assertEqual(
            {entry["label"] for entry in entries},
            {"lock", "logout", "suspend", "hibernate", "reboot", "shutdown"},
        )
        actions = {entry["label"]: entry["action"] for entry in entries}
        self.assertIn("/usr/lib/zenova/lock_screen.py", actions["lock"])
        self.assertIn("systemctl suspend", actions["suspend"])
        self.assertIn("systemctl reboot", actions["reboot"])
        self.assertIn("systemctl poweroff", actions["shutdown"])


if __name__ == "__main__":
    unittest.main()

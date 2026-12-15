import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/lib/zenova"))
from user_config_migrate import run_migrations


class UserConfigMigrationTests(unittest.TestCase):
    def test_additive_power_menu_migration_preserves_user_settings_and_backs_up(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            waybar = home / ".config/waybar/config"
            waybar.parent.mkdir(parents=True)
            waybar.write_text(json.dumps({
                "modules-right": ["network", "clock"],
                "clock": {"format": "custom"}
            }))
            style = home / ".config/waybar/style.css"
            style.write_text("window#waybar { background: #000; }")
            menu = home / ".config/labwc/menu.xml"
            menu.parent.mkdir(parents=True)
            menu.write_text('<openbox_menu><menu id="root-menu"><item label="Files"/></menu></openbox_menu>')
            rc = home / ".config/labwc/rc.xml"
            rc.write_text('<labwc_config><keyboard><keybind key="W-Return"/><keybind key="W-Escape"><action name="Execute" command="wlogout"/></keybind></keyboard></labwc_config>')

            changed = run_migrations(home)

            result = json.loads(waybar.read_text())
            self.assertEqual(result["modules-right"], ["network", "clock", "custom/power"])
            self.assertEqual(result["clock"], {"format": "custom"})
            self.assertIn("/usr/lib/zenova/wlogout-layout", result["custom/power"]["on-click"])
            self.assertTrue(waybar.with_name("config.zenova-backup-v1").exists())
            self.assertTrue(style.with_name("style.css.zenova-backup-v1").exists())
            self.assertIn("Power options", menu.read_text())
            self.assertIn("XF86PowerOff", rc.read_text())
            self.assertIn("/usr/lib/zenova/wlogout-layout", rc.read_text())
            self.assertEqual(json.loads((home / ".config/zenova/migrations.json").read_text())["version"], 1)
            self.assertEqual(len(changed), 4)

    def test_migration_is_idempotent(self):
        with tempfile.TemporaryDirectory() as temp:
            home = Path(temp)
            config = home / ".config/waybar/config"
            config.parent.mkdir(parents=True)
            config.write_text('{"modules-right": ["network"]}')
            run_migrations(home)
            first = config.read_text()
            changed = run_migrations(home)
            self.assertEqual(changed, [])
            self.assertEqual(config.read_text(), first)


if __name__ == "__main__":
    unittest.main()

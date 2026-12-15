import json
import sys
import tempfile
import unittest
from pathlib import Path

ZENOVA_LIB = Path(__file__).resolve().parents[1] / "config" / "includes.chroot" / "usr" / "lib" / "zenova"
sys.path.insert(0, str(ZENOVA_LIB))

import settings


class DesktopSettingsTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.old_user = settings.USER_SETTINGS
        self.old_system = settings.SYSTEM_DEFAULTS
        settings.USER_SETTINGS = root / "home" / ".config" / "zenova" / "settings.json"
        settings.SYSTEM_DEFAULTS = root / "etc" / "zenova-defaults.json"
        self.addCleanup(setattr, settings, "USER_SETTINGS", self.old_user)
        self.addCleanup(setattr, settings, "SYSTEM_DEFAULTS", self.old_system)

    def test_v1_preferences_migrate_without_losing_existing_choices(self):
        legacy = {
            "schema_version": 1,
            "dock": {"position": "left", "icon_size": 48, "magnification": False, "auto_hide": True},
            "appearance": {"theme": "light", "accent": "teal", "reduced_motion": True},
        }
        settings.USER_SETTINGS.parent.mkdir(parents=True)
        settings.USER_SETTINGS.write_text(json.dumps(legacy), encoding="utf-8")
        current = settings.load_settings()
        self.assertEqual(current["schema_version"], 4)
        self.assertEqual(current["dock"]["position"], "left")
        self.assertEqual(current["appearance"]["theme"], "light")
        self.assertEqual(current["launcher"]["favorites"], [])
        self.assertTrue(current["appearance"]["lock_wallpaper"].endswith("01-starry-dunes.svg"))

    def test_v2_preferences_gain_accessibility_defaults(self):
        settings.USER_SETTINGS.parent.mkdir(parents=True)
        settings.USER_SETTINGS.write_text(json.dumps({"schema_version": 2, "appearance": {"theme": "system"}}), encoding="utf-8")
        current = settings.load_settings()
        self.assertEqual(current["schema_version"], 4)
        self.assertFalse(current["appearance"]["high_contrast"])
        self.assertEqual(current["appearance"]["text_scale"], 100)
        self.assertIn("lock_wallpaper", current["appearance"])

    def test_invalid_accessibility_scale_is_rejected(self):
        with self.assertRaises(ValueError):
            settings.save_settings({"appearance": {"text_scale": 500}})

    def test_launcher_favorites_and_recent_are_persisted(self):
        saved = settings.save_settings({"launcher": {"favorites": ["org.example.Editor"], "recent": ["org.example.Terminal"]}})
        self.assertEqual(saved["launcher"]["favorites"], ["org.example.Editor"])
        self.assertEqual(settings.load_settings()["launcher"]["recent"], ["org.example.Terminal"])

    def test_invalid_accent_and_unbounded_recent_list_are_rejected(self):
        with self.assertRaises(ValueError):
            settings.save_settings({"appearance": {"accent": "not-a-colour"}})
        with self.assertRaises(ValueError):
            settings.save_settings({"launcher": {"recent": [f"app-{i}" for i in range(101)]}})

    def test_theme_css_contains_selected_accent(self):
        prefs = settings.migrate_settings({
            "schema_version": 4,
            "appearance": {"theme": "light", "accent": "teal"},
        })
        css = settings.theme_css(prefs).decode("utf-8")
        self.assertIn("#35c7b0", css)
        self.assertIn("#f4f6fc", css)
        self.assertIn("font-size: 13.0pt", css)
        high_contrast = settings.migrate_settings({"schema_version": 3, "appearance": {"high_contrast": True}})
        self.assertIn("#000000", settings.theme_css(high_contrast).decode("utf-8"))

    
    def test_v3_preferences_gain_lock_screen_wallpaper_default(self):
        legacy = {"schema_version": 3, "appearance": {"wallpaper": "/tmp/custom.svg"}}
        migrated = settings.migrate_settings(legacy)
        self.assertEqual(migrated["schema_version"], 4)
        self.assertEqual(migrated["appearance"]["wallpaper"], "/tmp/custom.svg")
        self.assertTrue(migrated["appearance"]["lock_wallpaper"].endswith("01-starry-dunes.svg"))

    def test_invalid_lock_wallpaper_path_is_rejected(self):
        with self.assertRaises(ValueError):
            settings.save_settings({"appearance": {"lock_wallpaper": 123}})

    def test_all_seven_builtin_wallpaper_assets_exist(self):
        asset_root = Path(__file__).resolve().parents[1] / "config" / "includes.chroot" / "usr" / "share" / "backgrounds" / "zenova"
        assets = [
            "01-aurora-flow.svg",
            "02-alpine-dusk.svg",
            "03-liquid-glass.svg",
            "04-cosmic-horizon.svg",
            "05-pacific-evening.svg",
            "lock/01-starry-dunes.svg",
            "lock/02-misty-lake.svg",
        ]
        for asset in assets:
            with self.subTest(asset=asset):
                self.assertTrue((asset_root / asset).is_file())
                self.assertGreater((asset_root / asset).stat().st_size, 500)


if __name__ == "__main__":
    unittest.main()

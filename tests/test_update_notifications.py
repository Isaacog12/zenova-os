import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
CHECK = ROOT / "config/includes.chroot/usr/bin/zenova-update-notify"
SERVICE = ROOT / "config/includes.chroot/etc/skel/.config/systemd/user/zenova-update-notify.service"
TIMER = ROOT / "config/includes.chroot/etc/skel/.config/systemd/user/zenova-update-notify.timer"


class UpdateNotificationTests(unittest.TestCase):
    def test_background_check_is_read_only_and_uses_cached_metadata(self):
        source = CHECK.read_text()
        self.assertIn("apt-get -s upgrade", source)
        self.assertIn("notify-send", source)
        self.assertNotIn("apt-get update", source)
        self.assertNotIn("apt-get install", source)
        self.assertNotIn("apt-get upgrade -y", source)

    def test_timer_runs_periodically_without_installing_updates(self):
        service = SERVICE.read_text()
        timer = TIMER.read_text()
        self.assertIn("ExecStart=/usr/bin/bash /usr/bin/zenova-update-notify", service)
        self.assertIn("OnUnitActiveSec=6h", timer)
        self.assertIn("Persistent=true", timer)


if __name__ == "__main__":
    unittest.main()

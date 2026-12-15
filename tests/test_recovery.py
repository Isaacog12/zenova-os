import unittest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'config/includes.chroot/usr/lib/zenova'))
from recovery import iter_partitions, is_live_media_partition, read_only_mount_options

class RecoverySafetyTests(unittest.TestCase):
    def test_partition_walker_only_returns_partitions(self):
        devices = [{"type": "disk", "children": [{"type": "part", "path": "/dev/sda1"}]}]
        self.assertEqual([item["path"] for item in iter_partitions(devices)], ["/dev/sda1"])

    def test_live_usb_partition_is_excluded(self):
        part = {"type": "part", "mountpoints": ["/run/live/medium"]}
        self.assertTrue(is_live_media_partition(part))
        self.assertFalse(is_live_media_partition({"type": "part", "mountpoints": ["/media/zenova/Data"]}))

    def test_read_only_options_are_filesystem_specific(self):
        self.assertIn("noload", read_only_mount_options("ext4"))
        self.assertIn("nologreplay", read_only_mount_options("btrfs"))
        self.assertIn("norecovery", read_only_mount_options("xfs"))
        self.assertTrue(read_only_mount_options("ntfs").startswith("ro,"))

    def test_unsupported_encrypted_volume_is_not_mounted(self):
        with self.assertRaises(ValueError):
            read_only_mount_options("crypto_LUKS")

if __name__ == "__main__":
    unittest.main()

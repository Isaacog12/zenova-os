import json
import unittest
from unittest.mock import patch
from installer.storage import Disk, StorageError, inspect_disks, make_plan


def sample_disk(**overrides):
    values = dict(
        path="/dev/sda", name="sda", size_bytes=128 * 1024**3,
        model="Test SSD", serial="SERIAL-001", wwn="", transport="sata",
        removable=False, read_only=False, partitions=(),
    )
    values.update(overrides)
    return Disk(**values)


class StoragePlanTests(unittest.TestCase):
    @patch("installer.storage.subprocess.run")
    def test_disk_discovery_reads_wwn(self, run):
        run.return_value.stdout = json.dumps({
            "blockdevices": [{
                "type": "disk",
                "path": "/dev/sda",
                "name": "sda",
                "size": 128 * 1024**3,
                "model": "Test SSD",
                "serial": "SERIAL-001",
                "wwn": "0x5000c500abcd1234",
                "tran": "sata",
                "rm": False,
                "ro": False,
                "children": [],
            }]
        })
        disks = inspect_disks()
        self.assertEqual(len(disks), 1)
        self.assertEqual(disks[0].wwn, "0x5000c500abcd1234")
        self.assertEqual(disks[0].stable_id(), "wwn:0x5000c500abcd1234")
        self.assertIn("WWN", run.call_args.args[0][-1])

    def test_stable_id_prefers_wwn_over_serial(self):
        disk = sample_disk(wwn="0x5000c500abcd1234")
        self.assertEqual(disk.stable_id(), "wwn:0x5000c500abcd1234")

    def test_stable_id_uses_serial_when_wwn_is_unavailable(self):
        disk = sample_disk(wwn="", serial="SERIAL-001")
        self.assertEqual(disk.stable_id(), "serial:SERIAL-001")

    def test_stable_id_has_documented_fallback(self):
        disk = sample_disk(wwn="", serial="")
        self.assertEqual(disk.stable_id(), "fallback:Test SSD:137438953472:/dev/sda")

    def test_alongside_plan_is_preview_only(self):
        plan = make_plan(sample_disk(), "alongside")
        self.assertEqual(plan["execution_status"], "NOT_IMPLEMENTED")
        self.assertEqual(plan["operations"], [])
        self.assertFalse(plan["destructive"])

    def test_erase_requires_explicit_acknowledgement(self):
        with self.assertRaises(StorageError):
            make_plan(sample_disk(), "erase")
        plan = make_plan(sample_disk(), "erase", confirm_erase=True)
        self.assertTrue(plan["destructive"])
        self.assertEqual(plan["operations"], [])

    def test_ignores_null_mountpoint_entries(self):
        disk = sample_disk(partitions=({"path": "/dev/sda1", "mountpoints": [None]},))
        plan = make_plan(disk, "manual")
        self.assertEqual(plan["execution_status"], "NOT_IMPLEMENTED")

    def test_refuses_read_only_disk(self):
        with self.assertRaises(StorageError):
            make_plan(sample_disk(read_only=True), "manual")

    def test_refuses_small_disk(self):
        with self.assertRaises(StorageError):
            make_plan(sample_disk(size_bytes=10 * 1024**3), "manual")

    def test_refuses_mounted_partitions(self):
        mounted = ({"path": "/dev/sda1", "mountpoints": ["/"]},)
        with self.assertRaises(StorageError):
            make_plan(sample_disk(partitions=mounted), "manual")


if __name__ == "__main__":
    unittest.main()

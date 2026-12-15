import unittest
from installer.storage import Disk, StorageError, make_plan


def sample_disk(**overrides):
    values = dict(
        path="/dev/sda", name="sda", size_bytes=128 * 1024**3,
        model="Test SSD", serial="SERIAL-001", transport="sata",
        removable=False, read_only=False, partitions=(),
    )
    values.update(overrides)
    return Disk(**values)


class StoragePlanTests(unittest.TestCase):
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

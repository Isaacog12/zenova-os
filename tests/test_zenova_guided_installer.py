import tempfile
from contextlib import nullcontext
import unittest
from pathlib import Path
from unittest.mock import patch

from installer import zenova_storage as storage


def part(path, start, size, *, fstype="", uuid="", partuuid="", parttype=""):
    return {
        "path": path, "start": start, "size": size, "partuuid": partuuid,
        "parttype": parttype, "fstype": fstype, "uuid": uuid, "mountpoints": [],
    }


class GuidedStorageTests(unittest.TestCase):
    def setUp(self):
        self.device_lock_patcher = patch.object(storage, "_device_lock", side_effect=lambda _path: nullcontext(-1))
        self.device_lock_patcher.start()
        self.addCleanup(self.device_lock_patcher.stop)
        self.path_check_patcher = patch.object(storage, "_assert_locked_path")
        self.path_check_patcher.start()
        self.addCleanup(self.path_check_patcher.stop)
        self.disk = "/dev/vda"
        self.esp = part(
            "/dev/vda1", 2048, 1024 * 1024 * 1024, fstype="vfat",
            uuid="esp-uuid", partuuid="esp-partuuid", parttype=storage.ESP_GUID,
        )
        self.windows = part(
            "/dev/vda2", 2099200, 100 * 1024**3, fstype="ntfs",
            uuid="windows-uuid", partuuid="windows-partuuid",
            parttype="e3c9e316-0b5c-4db8-817d-f92df00215ae",
        )
        self.before = [self.esp, self.windows]
        self.extent = {"start": 220000000, "end": 270000000,
                       "size_bytes": (50000001) * 512, "kind": "free"}
        self.node = {"path": self.disk, "type": "disk", "wwn": "wwn-test",
                     "serial": "serial-test", "model": "QEMU", "size": 500 * 1024**3}

    def test_parted_machine_parser_reads_free_extent_and_sector_size(self):
        output = (
            "/dev/vda:536870912000B:scsi:512:4096:gpt:QEMU HARDDISK:;\n"
            "1:2048s:2099199s:2097152s:fat32:EFI:boot, esp;\n"
            ":2100000s:2600000s:500001s:free;\n"
        )
        with patch.object(storage, "command", return_value=output):
            table, free, sector_size = storage._parted_layout(self.disk)
        self.assertEqual(table, "gpt")
        self.assertEqual(sector_size, 512)
        self.assertEqual(free[0]["start"], 2100000)
        self.assertEqual(free[0]["end"], 2600000)

    def test_4k_sector_free_extent_is_normalized_to_bytes(self):
        output = (
            "/dev/vda:536870912000B:scsi:4096:4096:gpt:QEMU HARDDISK:;\n"
            ":256s:5000000s:4999745s:free;\n"
        )
        with patch.object(storage, "command", return_value=output):
            _table, free, sector_size = storage._parted_layout(self.disk)
        self.assertEqual(sector_size, 4096)
        self.assertEqual(free[0]["start_bytes"], 256 * 4096)
        self.assertEqual(free[0]["end_bytes"], (5000000 + 1) * 4096 - 1)

    def test_unpartitioned_disk_remains_visible_for_advanced_mode(self):
        with patch.object(storage, "_lsblk", return_value=[{
            "type": "disk", "path": "/dev/vdb", "name": "vdb", "size": 50 * 1024**3,
            "children": [],
        }]), patch.object(storage, "_parted_layout", side_effect=storage.StorageError("no label")):
            disks = storage.inspect_disks()
        self.assertEqual(len(disks), 1)
        self.assertEqual(disks[0]["table"], "unknown")
        self.assertEqual(disks[0]["free"], [])
        self.assertIsNone(disks[0]["efi"])

    def test_multiple_efi_partitions_require_advanced_mode(self):
        second_esp = part(
            "/dev/vda3", 400000000, 1024 * 1024 * 1024, fstype="vfat",
            uuid="second-esp", partuuid="second-esp-partuuid", parttype=storage.ESP_GUID,
        )
        node = dict(self.node, children=[])
        with patch.object(storage, "_parted_layout", return_value=("gpt", [], 512)), \
             patch.object(storage, "_snapshot", return_value=[self.esp, self.windows, second_esp]):
            with self.assertRaisesRegex(storage.StorageError, "exactly one existing FAT EFI"):
                storage._assert_safe_disk(node, self.disk)

    def test_nonselected_or_stale_free_extent_aborts_before_any_write(self):
        with patch.object(storage, "_get_disk", return_value=self.node), \
             patch.object(storage, "_assert_safe_disk",
                          return_value=("gpt", self.before, [self.extent], self.esp, 512)), \
             patch.object(storage, "command") as run:
            with self.assertRaises(storage.StorageError):
                storage.prepare_free_space(self.disk, 210000001, self.extent["end"])
        run.assert_not_called()

    def test_changed_logical_sector_size_aborts_before_partition_creation(self):
        snapshots = [
            ("gpt", self.before, [self.extent], self.esp, 512),
            ("gpt", self.before, [self.extent], self.esp, 4096),
        ]
        with patch.object(storage, "_get_disk", return_value=self.node), \
             patch.object(storage, "_assert_safe_disk", side_effect=snapshots), \
             patch.object(storage, "_require_esp_capacity", return_value=40 * 1024**2), \
             patch.object(storage, "command") as run:
            with self.assertRaisesRegex(storage.StorageError, "logical sector size changed"):
                storage.prepare_free_space(self.disk, self.extent["start"], self.extent["end"])
        run.assert_not_called()

    def test_insufficient_efi_space_aborts_before_partition_creation(self):
        with patch.object(storage, "_get_disk", return_value=self.node), patch.object(storage, "_assert_safe_disk", return_value=("gpt", self.before, [self.extent], self.esp, 512)), patch.object(storage, "_require_esp_capacity", side_effect=storage.StorageError("EFI System Partition has only 2.0 MiB free")), patch.object(storage, "command") as run:
            with self.assertRaisesRegex(storage.StorageError, "only 2.0 MiB free"):
                storage.prepare_free_space(self.disk, self.extent["start"], self.extent["end"])
        run.assert_not_called()
    def test_existing_partition_overlap_aborts_before_any_write(self):
        overlap = {"start": 2000000, "end": 3000000,
                   "size_bytes": 1000001 * 512, "kind": "free"}
        with patch.object(storage, "_get_disk", return_value=self.node), \
             patch.object(storage, "_assert_safe_disk",
                          return_value=("gpt", self.before, [overlap], self.esp, 512)), \
             patch.object(storage, "_require_esp_capacity", return_value=40 * 1024**2), \
             patch.object(storage, "command") as run:
            with self.assertRaises(storage.StorageError):
                storage.prepare_free_space(self.disk, overlap["start"], overlap["end"])
        run.assert_not_called()

    def test_success_formats_only_the_new_root_partition_and_preserves_efi(self):
        root_blank = part("/dev/vda3", self.extent["start"],
                          (self.extent["end"] - self.extent["start"] + 1) * 512,
                          partuuid="new-root-partuuid")
        root_ready = dict(root_blank, fstype="ext4", uuid="root-filesystem-uuid")
        snapshots = [self.before + [root_blank], self.before + [root_blank],
                     self.before + [root_ready]]
        with tempfile.TemporaryDirectory() as temp:
            with patch.object(storage, "_get_disk", return_value=self.node), \
                 patch.object(storage, "_assert_safe_disk",
                              return_value=("gpt", self.before, [self.extent], self.esp, 512)), \
                 patch.object(storage, "_require_esp_capacity", return_value=40 * 1024**2), patch.object(storage, "_snapshot", side_effect=snapshots), \
                 patch.object(storage, "_parted_layout", return_value=("gpt", [], 512)), \
                 patch.object(storage, "command") as run, \
                 patch.object(storage.time, "sleep"), \
                 patch.object(storage, "PLAN_PATH", Path(temp) / "plan.json"):
                plan = storage.prepare_free_space(self.disk, self.extent["start"], self.extent["end"])
            mkfs = [call.args[0] for call in run.call_args_list
                    if call.args[0][0] == "mkfs.ext4"]
            self.assertEqual(len(mkfs), 1)
            self.assertEqual(mkfs[0][-1], "/dev/vda3")
            self.assertNotIn(self.esp["path"], mkfs[0])
            self.assertEqual(plan["efi"]["device"], self.esp["path"])
            self.assertEqual(plan["efi"]["uuid"], self.esp["uuid"])
            self.assertTrue((Path(temp) / "plan.json").is_file())

    def test_existing_partition_change_aborts_before_mkfs(self):
        root_blank = part("/dev/vda3", self.extent["start"],
                          (self.extent["end"] - self.extent["start"] + 1) * 512)
        changed_windows = dict(self.windows, size=self.windows["size"] + 512)
        with patch.object(storage, "_get_disk", return_value=self.node), \
             patch.object(storage, "_assert_safe_disk",
                          return_value=("gpt", self.before, [self.extent], self.esp, 512)), \
             patch.object(storage, "_require_esp_capacity", return_value=40 * 1024**2), patch.object(storage, "_snapshot", return_value=[self.esp, changed_windows, root_blank]), \
             patch.object(storage, "command") as run, \
             patch.object(storage.time, "sleep"):
            with self.assertRaisesRegex(storage.StorageError, "existing partition metadata changed"):
                storage.prepare_free_space(self.disk, self.extent["start"], self.extent["end"])
        self.assertFalse(any(call.args[0][0] == "mkfs.ext4" for call in run.call_args_list))


    def test_device_lock_is_acquired_before_revalidation_and_held_through_writes(self):
        events = []

        class Lock:
            def __enter__(self):
                events.append("lock-acquired")
                return 17
            def __exit__(self, *_args):
                events.append("lock-released")

        def get_disk(_path):
            events.append("revalidate")
            return self.node

        def run_command(args, timeout=30):
            if args[0] in {"parted", "mkfs.ext4"}:
                events.append(args[0])
            return ""

        with patch.object(storage, "_device_lock", return_value=Lock()), \
             patch.object(storage, "_get_disk", side_effect=get_disk), \
             patch.object(storage, "_assert_safe_disk", return_value=("gpt", self.before, [self.extent], self.esp, 512)), \
             patch.object(storage, "_require_esp_capacity", return_value=40 * 1024**2), \
             patch.object(storage, "_snapshot", side_effect=[self.before + [
                 part("/dev/vda3", self.extent["start"],
                      (self.extent["end"] - self.extent["start"] + 1) * 512,
                      partuuid="new-root-partuuid")
             ], self.before + [
                 part("/dev/vda3", self.extent["start"],
                      (self.extent["end"] - self.extent["start"] + 1) * 512,
                      partuuid="new-root-partuuid")
             ], self.before + [
                 part("/dev/vda3", self.extent["start"],
                      (self.extent["end"] - self.extent["start"] + 1) * 512,
                      fstype="ext4", uuid="root-filesystem-uuid",
                      partuuid="new-root-partuuid")
             ]]), \
             patch.object(storage, "_parted_layout", return_value=("gpt", [], 512)), \
             patch.object(storage, "command", side_effect=run_command), \
             patch.object(storage.time, "sleep"), \
             patch.object(storage, "PLAN_PATH", Path(tempfile.mkdtemp()) / "plan.json"):
            storage.prepare_free_space(self.disk, self.extent["start"], self.extent["end"])

        self.assertEqual(events[0], "lock-acquired")
        self.assertLess(events.index("lock-acquired"), events.index("revalidate"))
        self.assertLess(events.index("lock-acquired"), events.index("parted"))
        self.assertLess(events.index("parted"), events.index("mkfs.ext4"))
        self.assertEqual(events[-1], "lock-released")


    def test_device_path_change_aborts_before_partition_write(self):
        with patch.object(storage, "_get_disk", return_value=self.node), \
             patch.object(storage, "_assert_safe_disk",
                          return_value=("gpt", self.before, [self.extent], self.esp, 512)), \
             patch.object(storage, "_require_esp_capacity", return_value=40 * 1024**2), \
             patch.object(storage, "_assert_locked_path",
                          side_effect=storage.StorageError("path no longer identifies the locked device")), \
             patch.object(storage, "command") as run:
            with self.assertRaisesRegex(storage.StorageError, "path no longer identifies"):
                storage.prepare_free_space(self.disk, self.extent["start"], self.extent["end"])
        run.assert_not_called()

    def test_lock_contention_is_a_safe_stop(self):
        with patch.object(storage, "_device_lock", side_effect=storage.StorageError("already locked")):
            with self.assertRaisesRegex(storage.StorageError, "already locked"):
                storage.prepare_free_space(self.disk, self.extent["start"], self.extent["end"])

    def test_udevadm_settle_runs_after_mkfs_before_verifying_root(self):
        root_blank = part("/dev/vda3", self.extent["start"],
                          (self.extent["end"] - self.extent["start"] + 1) * 512,
                          partuuid="new-root-partuuid")
        root_ready = dict(root_blank, fstype="ext4", uuid="root-filesystem-uuid")
        snapshots = [self.before + [root_blank], self.before + [root_blank],
                     self.before + [root_ready]]
        with tempfile.TemporaryDirectory() as temp:
            with patch.object(storage, "_get_disk", return_value=self.node), \
                 patch.object(storage, "_assert_safe_disk",
                              return_value=("gpt", self.before, [self.extent], self.esp, 512)), \
                 patch.object(storage, "_require_esp_capacity", return_value=40 * 1024**2), \
                 patch.object(storage, "_snapshot", side_effect=snapshots), \
                 patch.object(storage, "_parted_layout", return_value=("gpt", [], 512)), \
                 patch.object(storage, "command") as run, \
                 patch.object(storage.time, "sleep"), \
                 patch.object(storage, "PLAN_PATH", Path(temp) / "plan.json"):
                storage.prepare_free_space(self.disk, self.extent["start"], self.extent["end"])
            calls = [call.args[0] for call in run.call_args_list]
            mkfs_idx = next(i for i, cmd in enumerate(calls) if cmd[0] == "mkfs.ext4")
            self.assertEqual(calls[mkfs_idx + 1], ["udevadm", "settle"])

    def test_missing_partition_plan_reports_actionable_error(self):
        with tempfile.TemporaryDirectory() as temp:
            missing = Path(temp) / "partition-plan.json"
            with self.assertRaisesRegex(storage.StorageError, "zenova-disk-picker"):
                storage.load_verified_plan(missing)



if __name__ == "__main__":
    unittest.main()

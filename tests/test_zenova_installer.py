"""Tests for Zenova Setup (the installer that replaced Calamares). No disks are touched."""
import importlib.util
import json
import sys
import types
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INST = ROOT / "config/includes.chroot/usr/lib/zenova/installer"


def load(name):
    spec = importlib.util.spec_from_file_location(name, INST / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


engine = load("engine")
logic = load("logic")
GB = 1000**3
SEC = 512


def fake_laptop():
    """One 256 GB disk, Windows layout, two big FULL partitions (the case from the spec)."""
    def sect(gb):
        return gb * GB // SEC
    parts = [
        {"node": "/dev/nvme0n1p1", "start": 2048, "size": sect(0.26), "type": engine.ESP_GUID},
        {"node": "/dev/nvme0n1p2", "start": 2048 + sect(0.26) + 2048, "size": sect(0.016), "type": engine.MSR_GUID},
        {"node": "/dev/nvme0n1p3", "start": 1050624, "size": sect(120), "type": engine.BASIC_GUID},
    ]
    parts.append({"node": "/dev/nvme0n1p4", "start": parts[2]["start"] + parts[2]["size"], "size": sect(100),
                  "type": engine.BASIC_GUID})
    total = sect(256)
    table = engine.parse_table(json.dumps({"partitiontable": {
        "label": "gpt", "device": "/dev/nvme0n1", "firstlba": 34, "lastlba": total - 34,
        "sectorsize": SEC, "partitions": parts}}))
    lsblk = [{"name": "/dev/nvme0n1", "type": "disk", "size": str(256 * GB), "rm": False, "model": "WD SN570",
              "children": [
                  {"name": "/dev/nvme0n1p1", "fstype": "vfat", "label": "SYSTEM", "mountpoints": [None]},
                  {"name": "/dev/nvme0n1p2", "fstype": None, "label": None, "mountpoints": [None]},
                  {"name": "/dev/nvme0n1p3", "fstype": "ntfs", "label": "Windows", "mountpoints": [None]},
                  {"name": "/dev/nvme0n1p4", "fstype": "ntfs", "label": "Data", "mountpoints": [None]}]}]
    return table, lsblk


def usage(node, fstype, mps):
    return {"/dev/nvme0n1p1": {"total": 260 * 10**6, "free": 180 * 10**6, "windows": False},
            "/dev/nvme0n1p3": {"total": 120 * GB, "free": 0, "windows": True},      # completely full
            "/dev/nvme0n1p4": {"total": 100 * GB, "free": 0, "windows": False}}.get(node)


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.saved = {k: getattr(engine, k) for k in ("lsblk", "read_table", "usage_of", "live_medium_disk", "disk_sectors")}
        table, lsblk = fake_laptop()
        engine.lsblk = lambda: lsblk
        engine.read_table = lambda dev: table
        engine.usage_of = usage
        engine.live_medium_disk = lambda: None
        engine.disk_sectors = lambda dev: 256 * GB // SEC
        self.inv = engine.inventory(uefi=True)

    def tearDown(self):
        for k, v in self.saved.items():
            setattr(engine, k, v)

    def items(self):
        return {i.get("node"): i for i in self.inv["drives"][0]["items"] if i["kind"] == "partition"}

    def test_every_partition_is_listed_even_when_full(self):
        items = self.items()
        self.assertEqual(sorted(items), ["/dev/nvme0n1p1", "/dev/nvme0n1p2", "/dev/nvme0n1p3", "/dev/nvme0n1p4"])
        self.assertEqual(items["/dev/nvme0n1p3"]["free"], 0)
        self.assertEqual(items["/dev/nvme0n1p4"]["free"], 0)

    def test_full_partitions_can_be_chosen(self):
        items = self.items()
        for node in ("/dev/nvme0n1p3", "/dev/nvme0n1p4"):
            self.assertTrue(items[node]["eligible"], node)

    def test_efi_and_reserved_partitions_cannot_be_chosen(self):
        items = self.items()
        self.assertFalse(items["/dev/nvme0n1p1"]["eligible"])
        self.assertFalse(items["/dev/nvme0n1p2"]["eligible"])
        self.assertIn("EFI", items["/dev/nvme0n1p1"]["reason"])

    def test_windows_partition_is_recognised(self):
        self.assertTrue(self.items()["/dev/nvme0n1p3"]["windows"])
        self.assertFalse(self.items()["/dev/nvme0n1p4"]["windows"])

    def test_tiny_gaps_are_not_listed_as_unallocated(self):
        self.assertFalse([i for i in self.inv["drives"][0]["items"] if i["kind"] == "free" and i["size"] < 10**9])

    def test_the_usb_zenova_started_from_is_never_selectable(self):
        engine.live_medium_disk = lambda: "/dev/nvme0n1"
        inv = engine.inventory(uefi=True)
        self.assertTrue(inv["drives"][0]["live_usb"])
        self.assertFalse(any(i["eligible"] for i in inv["drives"][0]["items"]))

    def test_find_item_rejects_stale_choices(self):
        with self.assertRaises(engine.InstallError):
            engine.find_item(self.inv, partition="/dev/nvme0n1p9")
        d, it = engine.find_item(self.inv, partition="/dev/nvme0n1p3")
        self.assertEqual(engine.choose_esp(self.inv, d, None), "/dev/nvme0n1p1")


class RuleTests(unittest.TestCase):
    base = dict(role="data", size_bytes=120 * GB, mounted_other=False, on_live_disk=False, uefi=True,
                esp_ok=True, esp_reason="", table_label="gpt", fstype="ntfs")

    def elig(self, **kw):
        return engine.partition_eligibility(**{**self.base, **kw})

    def test_normal_partition_ok(self):
        self.assertEqual(self.elig(), (True, ""))

    def test_rejections(self):
        for kw in ({"role": "esp"}, {"role": "reserved"}, {"role": "swap"}, {"size_bytes": 10 * GB},
                   {"on_live_disk": True}, {"esp_ok": False, "esp_reason": "no efi"},
                   {"uefi": False, "table_label": "gpt"}):
            with self.subTest(kw=kw):
                self.assertFalse(self.elig(**kw)[0])

    def test_free_space_rules(self):
        ok = dict(size_bytes=50 * GB, uefi=True, esp_ok=True, esp_reason="", table_label="gpt", primaries=3)
        self.assertTrue(engine.free_eligibility(**ok)[0])
        self.assertFalse(engine.free_eligibility(**{**ok, "size_bytes": 5 * GB})[0])
        self.assertFalse(engine.free_eligibility(**{**ok, "table_label": "dos"})[0])
        self.assertFalse(engine.free_eligibility(**{**ok, "uefi": False, "table_label": "dos", "primaries": 4})[0])

    def test_confirmation_phrases(self):
        self.assertEqual(engine.phrase_for("partition", "/dev/sda3"), "FORMAT /dev/sda3")
        self.assertEqual(engine.phrase_for("free", "/dev/sda"), "CREATE ON /dev/sda")


class SafetyTests(unittest.TestCase):
    def test_wrong_phrase_stops_before_anything_is_touched(self):
        table, lsblk = fake_laptop()
        saved = {k: getattr(engine, k) for k in ("inventory", "Installer")}
        engine.inventory = lambda: {"uefi": True, "ram": 0, "drives": [{"index": 0, "path": "/dev/nvme0n1", "live_usb": False,
            "items": [{"kind": "partition", "node": "/dev/nvme0n1p3", "eligible": True, "reason": "", "role": "data"}]}]}
        engine.Installer = lambda *a, **k: (_ for _ in ()).throw(AssertionError("must not start"))
        pw = Path("/tmp/zenova-test-pw")
        pw.write_text("correct-horse-9\n")
        try:
            args = types.SimpleNamespace(partition="/dev/nvme0n1p3", free=None, user="tife", password_file=str(pw),
                                         hostname="tife-zenova", confirm="yes", progress=False, esp=None, source=None,
                                         timezone="UTC", report=None, kernel_args="", keep_on_failure=False)
            with self.assertRaisesRegex(engine.InstallError, "confirmation"):
                engine.cmd_install(args)
        finally:
            for k, v in saved.items():
                setattr(engine, k, v)
            pw.unlink(missing_ok=True)

    def test_installer_never_formats_the_efi_partition(self):
        src = (INST / "engine.py").read_text()
        self.assertNotIn("mkfs.fat", src)
        self.assertNotIn("mkfs.vfat", src)
        self.assertEqual(src.count('"mkfs.ext4"'), 1)
        self.assertIn('run(["wipefs", "-a", node])', src)

    def test_preflight_refuses_ineligible_target(self):
        a = types.SimpleNamespace(esp=None, source=None)
        inv = {"uefi": True, "drives": []}
        drive = {"path": "/dev/sda", "live_usb": False}
        item = {"kind": "partition", "node": "/dev/sda1", "eligible": False, "reason": "EFI system partition."}
        inst = engine.Installer.__new__(engine.Installer)
        inst.a, inst.inv, inst.drive, inst.item = a, inv, drive, item
        inst.uefi, inst.disk, inst.esp, inst.node, inst.pre = True, "/dev/sda", "/dev/sda1", "/dev/sda1", {}
        with self.assertRaisesRegex(engine.InstallError, "EFI system partition"):
            inst.preflight()

    def test_target_is_cleaned_like_the_old_installer(self):
        src = (INST / "engine.py").read_text()
        for needle in ("AutomaticLoginEnable=True", "AutomaticLogin=zenova", "zenova-installer.desktop",
                       "usr/local/bin/zenova-install", "usr/lib/zenova/installer"):
            self.assertIn(needle, src)


class LogicTests(unittest.TestCase):
    def test_account_rules(self):
        self.assertIsNone(logic.validate_username("tife"))
        for bad in ("", "Tife", "1a", "root", "zenova", "a b"):
            self.assertIsNotNone(logic.validate_username(bad), bad)
        self.assertIsNone(logic.validate_password("correct-horse-9"))
        self.assertIsNotNone(logic.validate_password("short"))
        self.assertEqual(logic.hostname_for("tife"), "tife-zenova")

    def test_list_columns_match_the_windows_layout(self):
        table, lsblk = fake_laptop()
        saved = {k: getattr(engine, k) for k in ("lsblk", "read_table", "usage_of", "live_medium_disk", "disk_sectors")}
        engine.lsblk, engine.read_table, engine.usage_of = (lambda: lsblk), (lambda d: table), usage
        engine.live_medium_disk, engine.disk_sectors = (lambda: None), (lambda d: 256 * GB // SEC)
        try:
            inv = engine.inventory(uefi=True)
        finally:
            for k, v in saved.items():
                setattr(engine, k, v)
        rows = {i.get("node"): logic.item_columns(i) for i in inv["drives"][0]["items"] if i["kind"] == "partition"}
        self.assertEqual(rows["/dev/nvme0n1p3"], ("Partition 3: Windows", "120 GB", "0 KB", "NTFS · Windows"))
        self.assertEqual(rows["/dev/nvme0n1p1"][3], "System (EFI)")
        self.assertIn("formatted", logic.selection_summary(inv["drives"][0], [i for i in inv["drives"][0]["items"] if i.get("node") == "/dev/nvme0n1p4"][0]))

    def test_engine_args_keep_the_password_off_the_command_line(self):
        item = {"kind": "partition", "node": "/dev/sda3"}
        args = logic.engine_args(item, "tife", "/run/pw", "FORMAT /dev/sda3", "UTC")
        self.assertEqual(args[:3], ["install", "--partition", "/dev/sda3"])
        self.assertIn("--password-file", args)
        self.assertEqual(args[args.index("--confirm") + 1], "FORMAT /dev/sda3")
        free = logic.engine_args({"kind": "free", "disk": "/dev/sda", "start": 2048, "sectors": 4096}, "tife", "/run/pw", "x", "UTC")
        self.assertEqual(free[1:3], ["--free", "/dev/sda:2048:4096"])

    def test_progress_and_errors(self):
        self.assertEqual(logic.parse_progress("@@PROGRESS 42 Copying"), (42, "Copying"))
        self.assertIsNone(logic.parse_progress("[01:02] $ mkfs.ext4"))
        self.assertIn("in use", logic.friendly_error("ERROR: /dev/sda3 is in use (/media/x)"))

    def test_every_engine_flag_the_wizard_sends_exists(self):
        src = (INST / "engine.py").read_text()
        for flag in ("--partition", "--free", "--user", "--password-file", "--hostname", "--timezone", "--confirm",
                     "--progress", "--report"):
            self.assertIn(f'"{flag}"', src)


class WiringTests(unittest.TestCase):
    def read(self, rel):
        return (ROOT / rel).read_text(encoding="utf-8")

    def test_wizard_asks_only_for_username_and_password(self):
        w = self.read("config/includes.chroot/usr/lib/zenova/installer/wizard.py")
        self.assertIn('lbl("Username"', w)
        self.assertIn('lbl("Password"', w)
        for forbidden in ("Computer name", "Full name", "Timezone"):
            self.assertNotIn(forbidden, w)

    def test_wizard_lists_partitions_like_windows_setup(self):
        w = self.read("config/includes.chroot/usr/lib/zenova/installer/wizard.py")
        for text in ("Install now", "Where do you want to install Zenova?", '"Total size"', '"Free space"',
                     "Format and install", "Refresh"):
            self.assertIn(text, w)
        self.assertIn("full are listed too", w)

    def test_wizard_uses_sudo_not_a_root_window_and_blocks_closing(self):
        w = self.read("config/includes.chroot/usr/lib/zenova/installer/wizard.py")
        self.assertIn('"sudo", "-n"', w)
        self.assertIn("close-request", w)

    def test_launcher_and_packages(self):
        self.assertIn("installer/wizard.py", self.read("config/includes.chroot/usr/local/bin/zenova-install"))
        pk = "\n".join(p.read_text() for p in (ROOT / "config/package-lists").glob("*.chroot"))
        self.assertNotIn("\ncalamares\n", "\n" + pk)
        for need in ("python3-gi", "gir1.2-gtk-4.0", "rsync", "squashfs-tools", "os-prober", "efibootmgr", "ntfs-3g"):
            self.assertIn(f"\n{need}\n", "\n" + pk)
        self.assertFalse((ROOT / "config/includes.chroot/etc/calamares").exists())

    def test_desktop_entry_points_at_the_launcher(self):
        d = self.read("config/includes.chroot/usr/share/applications/zenova-installer.desktop")
        self.assertIn("Exec=/usr/local/bin/zenova-install", d)


if __name__ == "__main__":
    unittest.main()

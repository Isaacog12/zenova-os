from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class TestTest2InstallerAndUpdater(unittest.TestCase):
    def read(self, path):
        return (ROOT / path).read_text()

    def test_calamares_branding_has_slideshow_asset(self):
        branding = self.read("config/includes.chroot/etc/calamares/branding/zenova/branding.desc")
        slideshow = self.read("config/includes.chroot/etc/calamares/branding/zenova/show.qml")
        self.assertIn('slideshow: "show.qml"', branding)
        self.assertIn("slideshowAPI: 2", branding)
        self.assertIn("Presentation {", slideshow)
        self.assertIn("centeredText:", slideshow)

    def test_installer_launcher_runs_calamares_as_root(self):
        launcher = self.read("config/includes.chroot/usr/share/applications/zenova-installer.desktop")
        self.assertIn("TryExec=/usr/bin/calamares", launcher)
        self.assertIn("Exec=pkexec /usr/bin/calamares", launcher)
        self.assertIn("DBusActivatable=false", launcher)

    def test_live_image_contains_signed_uefi_boot_stack(self):
        packages = self.read("config/package-lists/zenova-desktop.list.chroot")
        for package in ("calamares", "grub-efi-amd64", "grub-efi-amd64-bin",
                        "grub-efi-amd64-signed", "shim-signed", "efibootmgr", "os-prober"):
            with self.subTest(package=package):
                self.assertIn(f"\n{package}\n", f"\n{packages}\n")

    def test_calamares_mounts_target_virtual_filesystems_and_efivars(self):
        mount = self.read("config/includes.chroot/etc/calamares/modules/mount.conf")
        for mountpoint in ("/proc", "/sys", "/dev", "/dev/pts", "/run", "/run/udev",
                           "/sys/firmware/efi/efivars"):
            with self.subTest(mountpoint=mountpoint):
                self.assertIn(f"mountPoint: {mountpoint}", mount)
        self.assertEqual(mount.count("efi: true"), 1)

    def test_calamares_execution_order_is_safe(self):
        settings = self.read("config/includes.chroot/etc/calamares/settings.conf")
        self.assertLess(settings.index("- mount"), settings.index("- unpackfs"))
        self.assertLess(settings.index("- fstab"), settings.index("- initramfs"))
        self.assertLess(settings.index("- initramfs"), settings.index("- bootloader"))

    def test_efi_partition_mount_and_filesystem_constraints(self):
        partition = self.read("config/includes.chroot/etc/calamares/modules/partition.conf")
        self.assertIn("mountPoint: /boot/efi", partition)
        self.assertIn("allowedFilesystemTypes: [fat32]", partition)
        self.assertIn("allowManualPartitioning: true", partition)

    def test_signed_grub_vendor_path_and_fallback_safety_are_preserved(self):
        grub = self.read("config/includes.chroot/etc/calamares/modules/bootloader.conf")
        self.assertIn("efiBootLoader: grub", grub)
        self.assertIn("efiBootloaderId: debian", grub)
        self.assertIn("installEFIFallback: false", grub)

    def test_windows_boot_discovery_is_enabled(self):
        grub = self.read("config/includes.chroot/etc/default/grub.d/zenova-os-prober.cfg")
        self.assertIn("GRUB_DISABLE_OS_PROBER=false", grub)

    def test_installer_validator_is_wired_into_ci(self):
        ci = self.read("scripts/validate-ci.sh")
        self.assertIn("scripts/validate-installer.sh", ci)
        self.assertIn("bash scripts/validate-installer.sh", ci)

    def test_updater_is_guarded_and_uses_apt(self):
        source = self.read("config/includes.chroot/usr/lib/zenova/update_manager.py")
        self.assertIn('"pkexec", "apt-get", "update"', source)
        self.assertIn('"--no-remove"', source)
        self.assertIn('"--only-upgrade"', source)
        self.assertIn("current_plan != approved_plan", source)
        self.assertNotIn("trusted=yes", source)


if __name__ == "__main__":
    unittest.main()

from pathlib import Path
import os
import subprocess
import tempfile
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
        self.assertIn("windowExpanding: fullscreen", branding)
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
        self.assertLess(settings.index("shellprocess@prepare-efi"), settings.index("- bootloader"))
        self.assertLess(settings.index("- bootloader"), settings.index("shellprocess@cleanup"))
        self.assertLess(settings.index("shellprocess@cleanup"), settings.index("- umount"))

    def test_existing_efi_partition_is_reused_at_boot_efi(self):
        partition = self.read("config/includes.chroot/etc/calamares/modules/partition.conf")
        self.assertIn("initialPartitioningChoice: none", partition)
        self.assertIn("allowManualPartitioning: true", partition)
        self.assertIn("mountPoint: /boot/efi", partition)
        self.assertIn("allowedFilesystemTypes: [fat32]", partition)
        self.assertIn("minimumSize: 32MiB", partition)

    def test_secure_boot_shim_uses_debian_directory_and_zenova_entry_label(self):
        grub = self.read("config/includes.chroot/etc/calamares/modules/bootloader.conf")
        wrapper = self.read("config/includes.chroot/usr/local/sbin/zenova-efibootmgr")
        self.assertIn('efiBootLoader: "sb-shim"', grub)
        self.assertIn('efiBootloaderId: "debian"', grub)
        self.assertIn('efiBootMgr: "/usr/local/sbin/zenova-efibootmgr"', grub)
        self.assertIn("installEFIFallback: false", grub)
        self.assertIn('args+=("Zenova")', wrapper)

    def test_windows_boot_discovery_is_enabled(self):
        grub = self.read("config/includes.chroot/etc/default/grub.d/zenova-os-prober.cfg")
        self.assertIn("GRUB_DISABLE_OS_PROBER=false", grub)

    def test_live_session_autostarts_installer_and_is_cleaned_from_target(self):
        autostart = self.read("config/includes.chroot/etc/xdg/autostart/zenova-installer.desktop")
        polkit = self.read("config/includes.chroot/etc/polkit-1/rules.d/49-zenova-live-installer.rules")
        hook = self.read("config/hooks/normal/010-enable-gdm.hook.chroot")
        cleanup = self.read("config/includes.chroot/etc/calamares/modules/shellprocess-cleanup.conf")
        prepare = self.read("config/includes.chroot/etc/calamares/modules/shellprocess-prepare-efi.conf")
        self.assertIn("Exec=/usr/bin/pkexec /usr/bin/calamares", autostart)
        self.assertIn('subject.user === "zenova"', polkit)
        self.assertIn("AutomaticLoginEnable=True", hook)
        self.assertIn("AutomaticLogin=zenova", hook)
        self.assertIn("chmod 0755 /usr/local/sbin/zenova-efibootmgr", hook)
        self.assertIn("/etc/xdg/autostart/zenova-installer.desktop", cleanup)
        self.assertIn("/etc/polkit-1/rules.d/49-zenova-live-installer.rules", cleanup)
        self.assertIn("AutomaticLoginEnable=True", cleanup)
        self.assertIn("AutomaticLogin=zenova", cleanup)
        self.assertIn("/usr/lib/shim/shimx64.efi.signed", prepare)
        self.assertIn("/usr/lib/grub/x86_64-efi-signed/grubx64.efi.signed", prepare)

    def test_live_boot_menus_auto_boot_with_recovery_key_window(self):
        grub = self.read("config/bootloaders/grub-pc/grub.cfg")
        isolinux = self.read("config/bootloaders/isolinux/isolinux.cfg")
        self.assertIn("set timeout=0", grub)
        self.assertIn("set timeout_style=hidden", grub)
        self.assertIn("timeout 1", isolinux)
        self.assertIn("LINUX_LIVE", grub)

    def test_efi_wrapper_relabels_entry_without_changing_vendor_path(self):
        wrapper = ROOT / "config/includes.chroot/usr/local/sbin/zenova-efibootmgr"
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            fake = temp / "efibootmgr"
            args_out = temp / "args.txt"
            fake.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$ARGS_OUT"\n')
            fake.chmod(0o755)
            env = os.environ.copy()
            env["ZENOVA_EFIBOOTMGR_REAL"] = str(fake)
            env["ARGS_OUT"] = str(args_out)
            subprocess.run(
                ["bash", str(wrapper), "-c", "-w", "-L", "debian", "-d", "/dev/vda",
                 "-p", "1", "-l", r"\EFI\debian\shimx64.efi"],
                check=True, env=env, capture_output=True, text=True,
            )
            args = args_out.read_text().splitlines()
            self.assertEqual(args[args.index("-L") + 1], "Zenova")
            self.assertIn(r"\EFI\debian\shimx64.efi", args)

    def test_installer_validator_is_wired_into_ci(self):
        ci = self.read("scripts/validate-ci.sh")
        self.assertIn("scripts/validate-installer.sh", ci)
        self.assertIn("bash scripts/validate-installer.sh", ci)

    def test_security_validator_passes_checked_in_configuration(self):
        result = subprocess.run(
            ["bash", "scripts/validate-security.sh"], cwd=ROOT,
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_updater_is_guarded_and_uses_apt(self):
        source = self.read("config/includes.chroot/usr/lib/zenova/update_manager.py")
        self.assertIn('"pkexec", "apt-get", "update"', source)
        self.assertIn('"--no-remove"', source)
        self.assertIn('"--only-upgrade"', source)
        self.assertIn("current_plan != approved_plan", source)
        self.assertNotIn("trusted=yes", source)


if __name__ == "__main__":
    unittest.main()

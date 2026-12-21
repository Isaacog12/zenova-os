from pathlib import Path
import os
import subprocess
import tempfile
import unittest
import yaml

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
        self.assertIn("TryExec=/usr/local/bin/zenova-disk-picker", launcher)
        self.assertIn("Exec=/usr/local/bin/zenova-disk-picker", launcher)
        self.assertIn("DBusActivatable=false", launcher)

    def test_custom_control_centre_launcher_and_quick_actions_use_shipped_apps(self):
        desktop = self.read("config/includes.chroot/usr/share/applications/zenova-control-center.desktop")
        source = self.read("config/includes.chroot/usr/lib/zenova/control_center.py")
        packages = self.read("config/package-lists/zenova-base.list.chroot") + self.read(
            "config/package-lists/zenova-desktop.list.chroot"
        )
        self.assertIn("Exec=python3 /usr/lib/zenova/control_center.py", desktop)
        self.assertIn("bluez", packages)
        for command in (
            "gnome-software", "nautilus", "gnome-text-editor", "mpv", "evince",
            "gnome-terminal", "firefox-esr", "gnome-control-center",
            "pavucontrol",
        ):
            with self.subTest(command=command):
                self.assertIn(command, packages)
                self.assertIn(command, source)
        self.assertIn('("Bluetooth", ["gnome-control-center", "bluetooth"])', source)
        for missing_command in (
            "thunar", "mousepad", "atril", "foot", "wdisplays",
            "nm-connection-editor",
        ):
            with self.subTest(command=missing_command):
                self.assertNotIn(missing_command, source)
        self.assertIn("GNOME Shell, Mutter and Wayland", source)
        self.assertNotIn("labwc", source)
        self.assertNotIn("Waybar", source)

    def test_dash2dock_download_is_pinned_and_requires_gnome_48_metadata(self):
        hook = self.read("config/hooks/normal/010-enable-gdm.hook.chroot")
        self.assertIn('GNOME_SHELL_VERSION="48"', hook)
        self.assertIn('metadata.get("shell-version", [])', hook)
        self.assertIn('EXTENSION_UUID="dash2dock-lite@icedman.github.com"', hook)
        self.assertIn("40df45f7da7672031227b0ea70ab94495c603ab92e373c09a3a1328ad31cfa64", hook)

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

    def test_calamares_shellprocess_instances_have_explicit_config_mappings(self):
        cases = (
            ("config/includes.chroot/etc/calamares/settings.conf",
             "cleanup", "shellprocess-cleanup.conf"),
            ("config/includes.chroot/etc/calamares-advanced/settings.conf",
             "cleanup", "shellprocess-cleanup.conf"),
            ("tests/qemu-acceptance/settings.conf",
             "acceptance-user", "shellprocess-acceptance-user.conf"),
            ("tests/qemu-acceptance/settings.conf",
             "acceptance-cleanup", "shellprocess-acceptance-cleanup.conf"),
            ("tests/qemu-acceptance/settings.conf",
             "cleanup", "shellprocess-cleanup.conf"),
        )
        for settings_path, instance_id, config_name in cases:
            settings = yaml.safe_load(self.read(settings_path))
            with self.subTest(settings=settings_path, instance=instance_id):
                self.assertIn(
                    {"id": instance_id, "module": "shellprocess", "config": config_name},
                    settings.get("instances", []),
                )
        advanced_config = self.read(
            "config/includes.chroot/etc/calamares-advanced/modules/shellprocess-cleanup.conf"
        )
        normal_config = self.read(
            "config/includes.chroot/etc/calamares/modules/shellprocess-cleanup.conf"
        )
        self.assertEqual(advanced_config, normal_config)

    def test_calamares_execution_order_is_safe(self):
        settings = self.read("config/includes.chroot/etc/calamares/settings.conf")
        self.assertLess(settings.index("- zenova-partition"), settings.index("- mount"))
        self.assertNotIn("- partition", settings)
        self.assertLess(settings.index("- mount"), settings.index("- unpackfs"))
        self.assertLess(settings.index("- fstab"), settings.index("- initramfs"))
        self.assertLess(settings.index("- bootloader"), settings.index("shellprocess@cleanup"))
        self.assertLess(settings.index("shellprocess@cleanup"), settings.index("- umount"))

    def test_existing_efi_partition_is_reused_at_boot_efi(self):
        partition = self.read("config/includes.chroot/etc/calamares/modules/partition.conf")
        self.assertIn("initialPartitioningChoice: none", partition)
        self.assertIn("allowManualPartitioning: true", partition)
        self.assertIn("mountPoint: /boot/efi", partition)
        self.assertIn("allowedFilesystemTypes: [fat32]", partition)
        self.assertIn("minimumSize: 32MiB", partition)
        settings = self.read("config/includes.chroot/etc/calamares/settings.conf")
        advanced = self.read("config/includes.chroot/etc/calamares-advanced/settings.conf")
        self.assertNotIn("- partition", settings)
        self.assertIn("- partition", advanced)
        module = self.read("installer/calamares-zenova-partition/main.py")
        self.assertIn('globalstorage.insert("efiSystemPartition", "/boot/efi")', module)
        self.assertIn('"fs": "fat32"', module)

    def test_secure_boot_grub_uses_zenova_fw_path_before_debian_fallback(self):
        grub = self.read("config/includes.chroot/etc/calamares/modules/bootloader.conf")
        wrapper = self.read("config/includes.chroot/usr/local/sbin/zenova-grub-install")
        self.assertIn('efiBootLoader: "grub"', grub)
        self.assertIn('grubInstall: "/usr/local/sbin/zenova-grub-install"', grub)
        self.assertIn('efiBootloaderId: "Zenova"', grub)
        self.assertIn("installEFIFallback: false", grub)
        self.assertIn("--uefi-secure-boot", wrapper)
        self.assertIn("EFI/Zenova", wrapper)
        self.assertIn("EFI/Zenova/grub.cfg", wrapper)
        self.assertIn("df -B1 --output=avail", wrapper)
        self.assertNotIn("df -PB1 --output=avail", wrapper)
        self.assertIn("free_bytes < 33554432", wrapper)
        self.assertIn("efibootmgr", wrapper)
        self.assertIn("Zenova", wrapper)

    def test_windows_boot_discovery_is_enabled(self):
        grub = self.read("config/includes.chroot/etc/default/grub.d/zenova-os-prober.cfg")
        self.assertIn("GRUB_DISABLE_OS_PROBER=false", grub)

    def test_live_session_autostarts_installer_and_is_cleaned_from_target(self):
        autostart = self.read("config/includes.chroot/etc/xdg/autostart/zenova-installer.desktop")
        polkit = self.read("config/includes.chroot/etc/polkit-1/rules.d/49-zenova-live-installer.rules")
        hook = self.read("config/hooks/normal/010-enable-gdm.hook.chroot")
        cleanup = self.read("config/includes.chroot/etc/calamares/modules/shellprocess-cleanup.conf")
        self.assertIn("Exec=/usr/local/bin/zenova-disk-picker", autostart)
        self.assertIn('subject.user === "zenova"', polkit)
        self.assertIn('"/usr/local/sbin/zenova-partition-prepare"', polkit)
        self.assertIn("AutomaticLoginEnable=True", hook)
        self.assertIn("AutomaticLogin=zenova", hook)
        self.assertIn("chmod 0755 /usr/local/sbin/zenova-grub-install", hook)
        self.assertIn("CALAMARES_MODULE_DIR=", hook)
        self.assertIn("/etc/xdg/autostart/zenova-installer.desktop", cleanup)
        self.assertIn("/etc/polkit-1/rules.d/49-zenova-live-installer.rules", cleanup)
        self.assertIn("AutomaticLoginEnable=True", cleanup)
        self.assertIn("AutomaticLogin=zenova", cleanup)
        self.assertIn("/usr/local/bin/zenova-disk-picker", cleanup)
        self.assertIn("/usr/local/sbin/zenova-partition-prepare", cleanup)

    def test_dconf_profile_contains_user_and_system_databases(self):
        profile = self.read("config/includes.chroot/etc/dconf/profile/user").splitlines()
        self.assertEqual(profile[0], "user-db:user")
        self.assertIn("system-db:local", profile)

    def test_greetd_tmpfiles_rule_is_not_shipped_with_gdm(self):
        stale = ROOT / "config/includes.chroot/etc/tmpfiles.d/zenova-tuigreet.conf"
        self.assertFalse(stale.exists(), "GDM image must not ship a tmpfiles rule for the absent _greetd account")

    def test_live_boot_menus_auto_boot_with_recovery_key_window(self):
        grub = self.read("config/bootloaders/grub-pc/grub.cfg")
        isolinux = self.read("config/bootloaders/isolinux/isolinux.cfg")
        syslinux = self.read("config/bootloaders/syslinux/syslinux.cfg")
        self.assertLess(grub.index("source /boot/grub/config.cfg"), grub.index("set timeout=0"))
        self.assertIn("set timeout_style=hidden", grub)
        self.assertIn("timeout 1", isolinux)
        self.assertIn("timeout 1", syslinux)
        self.assertIn("LINUX_LIVE", grub)

    def test_grub_wrapper_installs_securely_and_renames_only_new_entry(self):
        wrapper = ROOT / "config/includes.chroot/usr/local/sbin/zenova-grub-install"
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            esp = temp / "esp"
            esp.mkdir()
            microsoft = esp / "EFI" / "Microsoft" / "Boot"
            microsoft.mkdir(parents=True)
            windows_file = microsoft / "bootmgfw.efi"
            windows_file.write_bytes(b"unchanged Windows boot file")
            slash = chr(92)
            state = temp / "efi-state.txt"
            state.write_text(
                "Boot0000* Windows Boot Manager HD(1,GPT,abc)/File("
                + slash + "EFI" + slash + "Microsoft" + slash + "Boot" + slash
                + "bootmgfw.efi)\n"
            )
            grub_args = temp / "grub-args.txt"
            fake_efi = temp / "efibootmgr"
            fake_efi.write_text(
                '#!/usr/bin/env python3\n'
                'import os,sys\n'
                'from pathlib import Path\n'
                'p=Path(os.environ["ZENOVA_EFI_STATE"])\n'
                'args=sys.argv[1:]\n'
                'if args == ["-v"]:\n'
                ' print(p.read_text(), end=""); sys.exit(0)\n'
                'if len(args) >= 4 and args[0] == "-b" and args[2] == "-L":\n'
                ' lines=p.read_text().splitlines()\n'
                ' boot="Boot"+args[1]\n'
                ' lines=[(line.replace("Zenova", args[3], 1) if line.startswith(boot) else line) for line in lines]\n'
                ' p.write_text("\\n".join(lines)+"\\n"); sys.exit(0)\n'
                'sys.exit(2)\n'
            )
            fake_grub = temp / "grub-install"
            fake_grub.write_text(
                '#!/usr/bin/env python3\n'
                'import os,sys\n'
                'from pathlib import Path\n'
                'Path(os.environ["ZENOVA_GRUB_ARGS"]).write_text("\\n".join(sys.argv[1:]))\n'
                'esp=Path(next(a.split("=",1)[1] for a in sys.argv[1:] if a.startswith("--efi-directory=")))\n'
                '(esp/"EFI"/"Zenova").mkdir(parents=True, exist_ok=True)\n'
                '(esp/"EFI"/"Zenova"/"grub.cfg").write_text("search --fs-uuid\\\\n")\n'
                'p=Path(os.environ["ZENOVA_EFI_STATE"])\n'
                'slash=chr(92)\n'
                'p.write_text(p.read_text()+"Boot0001* Zenova HD(1,GPT,abc)/File("+slash+"EFI"+slash+"Zenova"+slash+"shimx64.efi)\\n")\n'
            )
            fake_efi.chmod(0o755)
            fake_grub.chmod(0o755)
            env = os.environ.copy()
            env["ZENOVA_GRUB_INSTALL_BIN"] = str(fake_grub)
            env["ZENOVA_EFIBOOTMGR_BIN"] = str(fake_efi)
            env["ZENOVA_EFI_STATE"] = str(state)
            env["ZENOVA_GRUB_ARGS"] = str(grub_args)
            result = subprocess.run(
                ["bash", str(wrapper), "--target=x86_64-efi", f"--efi-directory={esp}",
                 "--bootloader-id=Zenova", "--force"],
                check=False, env=env, capture_output=True, text=True,
            )
            self.assertEqual(
                result.returncode, 0,
                msg=f"GRUB wrapper failed (exit {result.returncode}).\\n"
                    f"stdout:\\n{result.stdout}\\nstderr:\\n{result.stderr}",
            )
            args = grub_args.read_text().splitlines()
            self.assertIn("--uefi-secure-boot", args)
            self.assertTrue((esp / "EFI" / "Zenova").is_dir())
            final_state = state.read_text()
            self.assertIn("Windows Boot Manager", final_state)
            self.assertIn("Zenova", final_state)
            self.assertIn("File(" + slash + "EFI" + slash + "Zenova" + slash + "shimx64.efi)", final_state)
            self.assertTrue((esp / "EFI" / "Zenova" / "grub.cfg").is_file())
            self.assertEqual(windows_file.read_bytes(), b"unchanged Windows boot file")

    def test_installer_validator_is_wired_into_ci(self):
        ci = self.read("scripts/validate-ci.sh")
        self.assertIn("scripts/validate-installer.sh", ci)
        self.assertIn("bash scripts/validate-installer.sh", ci)

    def test_security_validator_ignores_commented_nopasswd_but_rejects_active_rule(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            def put(relative, value):
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(value)

            put("config/package-lists/zenova-base.list.chroot",
                "apparmor\napparmor-utils\nfirewalld\nunattended-upgrades\n")
            put("config/auto/config", "security=apparmor\n")
            put("config/includes.chroot/etc/default/grub.d/10-zenova-security.cfg",
                "security=apparmor\n")
            put("config/includes.chroot/etc/apt/apt.conf.d/20auto-upgrades",
                'APT::Periodic::Update-Package-Lists "1";\nAPT::Periodic::Unattended-Upgrade "1";\n')
            put("config/includes.chroot/etc/apt/apt.conf.d/52zenova-security-upgrades",
                'origin=Debian,codename=${distro_codename}-security,label=Debian-Security\n'
                'Unattended-Upgrade::Automatic-Reboot "false";\n')
            put("config/includes.chroot/etc/sysctl.d/90-zenova-hardening.conf",
                "kernel.dmesg_restrict = 1\n")
            put("config/hooks/normal/010-enable-gdm.hook.chroot",
                "systemctl enable apparmor.service\nsystemctl enable firewalld.service\n"
                "systemctl enable gdm3.service\n")
            put("config/includes.chroot/etc/firewalld/zones/public.xml",
                '<?xml version="1.0"?><zone target="DROP"><short>Public</short></zone>')
            sudoers = root / "config/includes.chroot/etc/sudoers.d/zenova"
            sudoers.parent.mkdir(parents=True, exist_ok=True)
            sudoers.write_text("# Example only: NOPASSWD: ALL\n")

            env = os.environ.copy()
            env["ZENOVA_SECURITY_ROOT"] = str(root)
            command = ["bash", str(ROOT / "scripts/validate-security.sh")]
            result = subprocess.run(command, cwd=ROOT, env=env,
                                    capture_output=True, text=True, check=False)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

            sudoers.write_text("# Comment remains harmless\nzenova ALL=(ALL) NOPASSWD: ALL\n")
            result = subprocess.run(command, cwd=ROOT, env=env,
                                    capture_output=True, text=True, check=False)
            self.assertNotEqual(result.returncode, 0, result.stdout)
            self.assertIn("no active passwordless sudo rules", result.stderr)

    def test_security_validator_passes_checked_in_configuration(self):
        result = subprocess.run(
            ["bash", "scripts/validate-security.sh"], cwd=ROOT,
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_guided_partition_flow_revalidates_and_never_formats_existing_partitions(self):
        storage = self.read("installer/zenova_storage.py")
        picker = self.read("installer/zenova_disk_picker.py")
        helper = self.read("installer/zenova-partition-prepare")
        self.assertIn("selected free extent", storage)
        self.assertIn("old_after != before", storage)
        self.assertIn("verify_old != before", storage)
        self.assertIn('"mkfs.ext4", "-F", "-L", "ZenovaRoot", root["path"]', storage)
        self.assertIn("Confirm Zenova installation", picker)
        self.assertIn("will NOT be formatted", picker)
        self.assertIn("Advanced partitioning", picker)
        self.assertIn("prepare_free_space", helper)

    def test_calamares_custom_job_passes_only_root_and_existing_efi(self):
        module = self.read("installer/calamares-zenova-partition/main.py")
        self.assertIn('globalstorage.insert("partitions", partitions)', module)
        self.assertIn('globalstorage.insert("efiSystemPartition", "/boot/efi")', module)
        self.assertIn('globalstorage.insert("firmwareType", "efi")', module)
        self.assertIn('globalstorage.insert("bootLoader", {"installPath": plan["disk"]})', module)
        self.assertNotIn('globalstorage.insert("bootloader",', module)
        self.assertIn('"mountPoint": "/"', module)
        self.assertIn('"mountPoint": "/boot/efi"', module)
    def test_updater_is_guarded_and_uses_apt(self):
        source = self.read("config/includes.chroot/usr/lib/zenova/update_manager.py")
        self.assertIn('"pkexec", "apt-get", "update"', source)
        self.assertIn('"--no-remove"', source)
        self.assertIn('"--only-upgrade"', source)
        self.assertIn("current_plan != approved_plan", source)
        self.assertNotIn("trusted=yes", source)


    def test_online_zenova_dock_update_is_versioned_and_digest_verified(self):
        updater = self.read("config/includes.chroot/usr/lib/zenova/update_manager.py")
        workflow = self.read(".github/workflows/publish-dock-update.yml")
        package = self.read("updates/dock-performance/DEBIAN/control")
        dock = self.read("updates/dock-performance/etc/dconf/db/local.d/01-zenova-dock-performance")
        baseline = self.read("config/hooks/normal/015-install-dock-baseline.hook.chroot")
        self.assertIn("releases/tags/zenova-dock-update", updater)
        self.assertIn("sha256:", updater)
        self.assertIn("hashlib.sha256", updater)
        self.assertIn("pkexec", updater)
        self.assertIn("zenova-dock-performance_", updater)
        self.assertIn("_all\\.deb", updater)
        self.assertIn("tag_name: zenova-dock-update", workflow)
        self.assertIn("contents: write", workflow)
        self.assertIn("Version: 1.0.1", package)
        self.assertIn("animation-fps=30", dock)
        self.assertIn("animation-magnify=0.16", dock)
        self.assertIn("animate-icons=false", dock)
        self.assertIn("Version: 1.0.0", baseline)

    def test_qemu_acceptance_downloads_matching_iso_artifact_name(self):
        build_wf = self.read(".github/workflows/build-live-image.yml")
        qemu_wf = self.read(".github/workflows/zenova-qemu-acceptance.yml")
        self.assertIn("name: zenova-production-iso-and-diagnostics", build_wf)
        self.assertIn("--name zenova-production-iso-and-diagnostics", qemu_wf)

    def test_grub_wrapper_matches_efi_path_case_insensitively(self):
        wrapper = ROOT / "config/includes.chroot/usr/local/sbin/zenova-grub-install"
        with tempfile.TemporaryDirectory() as temp:
            temp = Path(temp)
            esp = temp / "esp"
            esp.mkdir()
            slash = chr(92)
            state = temp / "efi-state.txt"
            state.write_text("Boot0000* Windows Boot Manager HD(1,GPT,abc)/File("
                             + slash + "EFI" + slash + "Microsoft" + slash + "Boot"
                             + slash + "bootmgfw.efi)\n")
            efi_calls = temp / "efi-calls.txt"
            fake_efi = temp / "efibootmgr"
            fake_efi.write_text(
                '#!/usr/bin/env python3\n'
                'import os,sys\n'
                'from pathlib import Path\n'
                'with open(os.environ["ZENOVA_EFI_CALLS"], "a") as log:\n'
                ' log.write(" ".join(sys.argv[1:]) + "\\n")\n'
                'p=Path(os.environ["ZENOVA_EFI_STATE"])\n'
                'if sys.argv[1:] == ["-v"]:\n'
                ' print(p.read_text(), end=""); sys.exit(0)\n'
                'sys.exit(2)\n'
            )
            fake_grub = temp / "grub-install"
            fake_grub.write_text(
                '#!/usr/bin/env python3\n'
                'import os,sys\n'
                'from pathlib import Path\n'
                'esp=Path(next(a.split("=",1)[1] for a in sys.argv[1:] if a.startswith("--efi-directory=")))\n'
                '(esp/"EFI"/"Zenova").mkdir(parents=True, exist_ok=True)\n'
                '(esp/"EFI"/"Zenova"/"grub.cfg").write_text("search --fs-uuid\\n")\n'
                'p=Path(os.environ["ZENOVA_EFI_STATE"])\n'
                'slash=chr(92)\n'
                'p.write_text(p.read_text()+"Boot0001* Zenova HD(1,GPT,abc)/File("+slash+"EFI"+slash+"zenova"+slash+"shimx64.efi)\\n")\n'
            )
            fake_efi.chmod(0o755)
            fake_grub.chmod(0o755)
            env = os.environ.copy()
            env["ZENOVA_GRUB_INSTALL_BIN"] = str(fake_grub)
            env["ZENOVA_EFIBOOTMGR_BIN"] = str(fake_efi)
            env["ZENOVA_EFI_STATE"] = str(state)
            env["ZENOVA_EFI_CALLS"] = str(efi_calls)
            result = subprocess.run(
                ["bash", str(wrapper), "--target=x86_64-efi", f"--efi-directory={esp}",
                 "--bootloader-id=Zenova", "--force"],
                check=False, env=env, capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertNotIn("-L Zenova", efi_calls.read_text())


if __name__ == "__main__":
    unittest.main()

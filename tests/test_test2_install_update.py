from pathlib import Path
import ast
import unittest
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]

class TestTest2InstallAndUpdateFeatures(unittest.TestCase):
    def test_desktop_validator_parses_calamares_and_greetd_configuration(self):
        validator = (ROOT / "scripts/validate-desktop.sh").read_text()
        self.assertIn("yaml.safe_load", validator)
        self.assertIn("tomllib.loads", validator)
        self.assertIn("desktop-file-validate", validator)

    def test_calamares_is_installed_in_live_image(self):
        packages = (ROOT / "config/package-lists/zenova-desktop.list.chroot").read_text()
        self.assertIn("\ncalamares\n", "\n" + packages)
        self.assertIn("\ngrub-efi-amd64-bin\n", "\n" + packages)
        self.assertIn("\nxfsprogs\n", "\n" + packages)
        self.assertIn("\nos-prober\n", "\n" + packages)

    def test_calamares_branding_uses_supported_style_keys(self):
        branding = (ROOT / "config/includes.chroot/etc/calamares/branding/zenova/branding.desc").read_text()
        self.assertIn("SidebarBackground:", branding)
        self.assertIn("SidebarText:", branding)
        self.assertIn("SidebarTextCurrent:", branding)
        self.assertIn("SidebarBackgroundCurrent:", branding)

    def test_calamares_has_manual_partitioning_and_bootloader_steps(self):
        settings = (ROOT / "config/includes.chroot/etc/calamares/settings.conf").read_text()
        partition = (ROOT / "config/includes.chroot/etc/calamares/modules/partition.conf").read_text()
        self.assertIn("      - partition", settings)
        self.assertIn("      - unpackfs", settings)
        self.assertIn("      - bootloader", settings)
        self.assertIn("allowManualPartitioning: true", partition)
        self.assertIn('- directory: "/"\n', partition)
        self.assertIn("mountpoint: efi", partition)
        mount = (ROOT / "config/includes.chroot/etc/calamares/modules/mount.conf").read_text()
        for mountpoint in ("/proc", "/sys", "/dev", "/dev/pts", "/run", "/sys/firmware/efi/efivars"):
            self.assertIn(mountpoint, mount)
        grub = (ROOT / "config/includes.chroot/etc/default/grub.d/zenova-os-prober.cfg").read_text()
        self.assertIn("GRUB_DISABLE_OS_PROBER=false", grub)

    def test_installer_launcher_uses_calamares(self):
        launcher = (ROOT / "config/includes.chroot/usr/share/applications/zenova-installer.desktop").read_text()
        self.assertIn("Exec=pkexec calamares", launcher)
        self.assertNotIn("Preview", launcher)

    def test_context_menu_launches_calamares_and_keeps_preview_separate(self):
        menu = (ROOT / "config/includes.chroot/etc/skel/.config/labwc/menu.xml").read_text()
        self.assertIn('command="pkexec calamares"', menu)
        self.assertIn("Storage Plan Preview (Developer)", menu)

    def test_installed_system_grub_keeps_apparmor_enabled(self):
        grub = (ROOT / "config/includes.chroot/etc/default/grub.d/10-zenova-security.cfg").read_text()
        hook = (ROOT / "config/hooks/normal/010-enable-greetd.hook.chroot").read_text()
        self.assertIn("security=apparmor", grub)
        self.assertIn("systemctl enable apparmor.service", hook)

    def test_firewall_default_zone_drops_unsolicited_inbound(self):
        zone_path = ROOT / "config/includes.chroot/etc/firewalld/zones/public.xml"
        zone = ET.parse(zone_path).getroot()
        self.assertEqual(zone.tag, "zone")
        self.assertEqual(zone.attrib.get("target"), "DROP")
        forbidden = {"service", "port", "protocol", "forward-port", "icmp-block"}
        self.assertFalse(any(child.tag in forbidden for child in zone))

    def test_checksum_verifier_resolves_relative_paths_before_chdir(self):
        source = (ROOT / "scripts/verify-checksum.sh").read_text()
        self.assertIn("Resolve both paths before changing directory", source)
        self.assertIn("pwd -P", source)

    def test_greetd_uses_the_zenova_wayland_session_wrapper(self):
        config = (ROOT / "config/includes.chroot/etc/greetd/config.toml").read_text()
        wrapper = (ROOT / "config/includes.chroot/usr/local/bin/zenova-session").read_text()
        self.assertIn("/usr/local/bin/zenova-session", config)
        self.assertIn("XDG_SESSION_TYPE=wayland", wrapper)
        self.assertIn("XDG_CURRENT_DESKTOP=labwc", wrapper)
        self.assertIn("exec labwc", wrapper)

    def test_session_starts_installed_polkit_agent(self):
        autostart = (ROOT / "config/includes.chroot/etc/skel/.config/labwc/autostart").read_text()
        self.assertIn("command -v lxpolkit", autostart)
        self.assertIn("lxpolkit", autostart)

    def test_control_center_uses_gtk4_widget_traversal(self):
        source = (ROOT / "config/includes.chroot/usr/lib/zenova/control_center.py").read_text()
        self.assertIn("get_first_child()", source)
        self.assertIn("get_next_sibling()", source)

    def test_security_validator_checks_expected_policy_without_silent_exit(self):
        validator = (ROOT / "scripts/validate-security.sh").read_text()
        self.assertIn("set -uo pipefail", validator)
        self.assertIn('Unattended-Upgrade::Automatic-Reboot "false";', validator)
        self.assertIn("Security validation failed", validator)
        self.assertIn("GRUB_SECURITY", validator)
        self.assertIn("Default public firewall zone", validator)

    def test_ci_pins_validation_and_requires_manual_iso_build(self):
        gitlab = (ROOT / ".gitlab-ci.yml").read_text()
        self.assertIn("--branch test-2", gitlab)
        self.assertIn("when: manual", gitlab)
        workflow = (ROOT / ".github/workflows/build-live-image.yml").read_text()
        self.assertIn("branches: [test-2]", workflow)
        self.assertIn("inputs.build_iso", workflow)

    def test_updater_is_valid_python_and_uses_guarded_apt(self):
        updater_path = ROOT / "config/includes.chroot/usr/lib/zenova/update_manager.py"
        source = updater_path.read_text()
        ast.parse(source)
        self.assertIn('"pkexec", "apt-get", "update"', source)
        self.assertIn('"--no-remove"', source)
        self.assertIn('"--only-upgrade"', source)
        self.assertIn("def pinned_package_specs", source)
        self.assertIn("current_plan != approved_plan", source)
        self.assertNotIn("trusted=yes", source)

    def test_updater_launcher_points_to_installed_script(self):
        launcher = (ROOT / "config/includes.chroot/usr/share/applications/zenova-update-manager.desktop").read_text()
        self.assertIn("Exec=python3 /usr/lib/zenova/update_manager.py", launcher)

if __name__ == "__main__":
    unittest.main()

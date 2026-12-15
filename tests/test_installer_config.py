import unittest
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
CALAMARES = ROOT / 'config/includes.chroot/etc/calamares'
PACKAGES = ROOT / 'config/package-lists/zenova-desktop.list.chroot'
BASE_PACKAGES = ROOT / 'config/package-lists/zenova-base.list.chroot''

def load_yaml(relative):
    with (CALAMARES / relative).open(encoding='utf-8') as handle:
        return yaml.safe_load(handle)

class CalamaresConfigurationTests(unittest.TestCase):
    def test_installer_sequence_has_review_install_progress_and_finish(self):
        config = load_yaml('settings.conf')
        phases = config['sequence']
        shown = phases[0]['show']
        executed = phases[1]['exec']
        finished = phases[2]['show']
        self.assertEqual(shown, ['welcome', 'locale', 'keyboard', 'partition', 'users', 'summary'])
        self.assertIn('partition', executed)
        self.assertIn('unpackfs', executed)
        self.assertIn('bootloader', executed)
        self.assertIn('umount', executed)
        self.assertEqual(finished, ['finished'])
        self.assertTrue(config['prompt-install'])
        self.assertTrue(config['disable-cancel-during-exec'])

    def test_partitioning_requires_a_choice_and_preserves_efi_mount(self):
        config = load_yaml('modules/partition.conf')
        self.assertEqual(config['initialPartitioningChoice'], 'none')
        self.assertEqual(config['defaultFileSystemType'], 'ext4')
        self.assertEqual(config['efi']['mountPoint'], '/boot/efi')
        self.assertEqual(config['efi']['minimumSize'], '32MiB')
        self.assertFalse(config['enableLuksAutomatedPartitioning'])
        self.assertIn('live-*', config['essentialMounts'])
        self.assertIn('ventoy', config['essentialMounts'])
        restrictions = config['directoryFilesystemRestrictions']
        root_rule = next(rule for rule in restrictions if rule['mountpoint'] == '/')
        efi_rule = next(rule for rule in restrictions if rule['mountpoint'] == 'efi')
        self.assertEqual(root_rule['allowedFilesystemTypes'], ['ext4', 'btrfs', 'xfs'])
        self.assertEqual(efi_rule['allowedFilesystemTypes'], ['fat32'])

    def test_live_squashfs_is_the_installer_source(self):
        config = load_yaml('modules/unpackfs.conf')
        self.assertEqual(config['unpack'][0]['source'], '/run/live/medium/live/filesystem.squashfs')
        self.assertEqual(config['unpack'][0]['sourcefs'], 'squashfs')
        self.assertEqual(config['unpack'][0]['destination'], '')

    def test_finished_screen_offers_user_confirmed_reboot(self):
        config = load_yaml('modules/finished.conf')
        self.assertEqual(config['restartNowMode'], 'user-checked')
        self.assertEqual(config['restartNowCommand'], 'systemctl -i reboot')

    def test_bootloader_is_grub_for_uefi_and_bios(self):
        config = load_yaml('modules/bootloader.conf')
        self.assertEqual(config['efiBootLoader'], 'grub')
        self.assertEqual(config['grubInstall'], 'grub-install')
        self.assertEqual(config['grubCfg'], '/boot/grub/grub.cfg')
        self.assertEqual(config['efiBootloaderId'], 'debian')
        self.assertFalse(config['installEFIFallback'])
        grub_defaults = ROOT / 'config/includes.chroot/etc/default/grub.d/zenova-os-prober.cfg'
        self.assertIn('GRUB_DISABLE_OS_PROBER=false', grub_defaults.read_text(encoding='utf-8'))

    def test_installer_and_storage_preview_are_separate_apps(self):
        installer = ROOT / 'config/includes.chroot/usr/share/applications/zenova-installer.desktop'
        preview = ROOT / 'config/includes.chroot/usr/share/applications/zenova-storage-preview.desktop'
        self.assertIn('Exec=pkexec calamares', installer.read_text(encoding='utf-8'))
        self.assertIn('installer_gui.py', preview.read_text(encoding='utf-8'))

    def test_zenova_branding_and_dark_stylesheet_are_configured(self):
        branding = load_yaml('branding/zenova/branding.desc')
        self.assertEqual(branding['componentName'], 'zenova')
        self.assertEqual(branding['strings']['productName'], 'Zenova OS')
        self.assertEqual(branding['strings']['bootloaderEntryName'], 'Zenova')
        stylesheet = CALAMARES / 'branding/zenova/stylesheet.qss'
        self.assertIn('#6c5ce7', stylesheet.read_text(encoding='utf-8'))

    def test_required_installer_tools_are_in_live_package_profile(self):
        packages = set(PACKAGES.read_text(encoding='utf-8').split())
        for package in ('calamares', 'qt6-wayland', 'rsync', 'squashfs-tools', 'parted', 'dosfstools', 'ntfs-3g', 'xfsprogs', 'exfatprogs', 'grub2-common', 'grub-efi-amd64-bin', 'grub-pc-bin', 'efibootmgr', 'os-prober'):
            self.assertIn(package, packages)
        base_packages = set(BASE_PACKAGES.read_text(encoding='utf-8').split())
        self.assertIn('btrfs-progs', base_packages)
        self.assertIn('cryptsetup', base_packages)

if __name__ == '__main__':
    unittest.main()

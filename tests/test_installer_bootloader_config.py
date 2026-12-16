import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class InstallerBootloaderConfigTests(unittest.TestCase):
    def test_calamares_does_not_overwrite_existing_uefi_fallback_loader(self):
        config = (ROOT / "config/includes.chroot/etc/calamares/modules/bootloader.conf").read_text()
        self.assertIn("installEFIFallback: false", config)
        self.assertIn("overwrites", config)

    def test_debian_grub_vendor_directory_is_preserved(self):
        config = (ROOT / "config/includes.chroot/etc/calamares/modules/bootloader.conf").read_text()
        self.assertIn("efiBootloaderId: debian", config)
        self.assertIn("vendor directory /EFI/debian", config)


if __name__ == "__main__":
    unittest.main()

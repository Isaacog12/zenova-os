import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class UpdateDeliveryTests(unittest.TestCase):
    def test_deb_builder_discovers_all_zenova_user_space_features(self):
        source = (ROOT / "scripts/build-zenova-deb.sh").read_text()
        self.assertIn('find "$source_root/usr/lib/zenova"', source)
        self.assertIn('find "$source_root/usr/bin"', source)
        self.assertIn('find "$source_root/usr/share/applications"', source)
        self.assertIn('find "$source_root/usr/share/backgrounds/zenova"', source)
        self.assertIn('usr/share/keyrings/zenova-archive-keyring.gpg', source)
        self.assertIn('etc/apt/sources.list.d/zenova.list', source)

    def test_iso_source_bootstrap_pins_https_and_key_fingerprint(self):
        source = (ROOT / "scripts/configure-zenova-apt-source.sh").read_text()
        self.assertIn('[[ "$repo_url" == https://*', source)
        self.assertIn('actual" == "$expected"', source)
        self.assertIn("signed-by=/usr/share/keyrings/zenova-archive-keyring.gpg", source)
        self.assertNotIn("trusted=yes", source)

    def test_updater_refuses_to_report_current_when_zenova_source_is_missing(self):
        source = (ROOT / "config/includes.chroot/usr/lib/zenova/update_manager.py").read_text()
        self.assertIn('/etc/apt/sources.list.d/zenova.list', source)
        self.assertIn('/usr/share/keyrings/zenova-archive-keyring.gpg', source)
        self.assertIn('signed-by=/usr/share/keyrings/zenova-archive-keyring.gpg', source)
        self.assertIn('_show_bootstrap_required', source)
        self.assertIn('dpkg-query', source)
        self.assertIn('install ok installed', source)

    def test_existing_install_bootstrap_pins_key_before_adding_apt_source(self):
        source = (ROOT / "scripts/bootstrap-zenova-updates.sh").read_text()
        self.assertIn("curl --fail", source)
        self.assertIn('actual" == "$expected"', source)
        self.assertIn("signed-by=/usr/share/keyrings/zenova-archive-keyring.gpg", source)
        self.assertIn("apt-get update", source)
        self.assertIn("apt-get -o Dpkg::Options::=--force-confold install --no-install-recommends zenova-desktop", source)
        self.assertNotIn("trusted=yes", source)

    def test_signed_repository_builder_requires_external_signing_material(self):
        source = (ROOT / "scripts/build-signed-apt-repository.sh").read_text()
        self.assertIn('ZENOVA_APT_SIGNING_KEY_FILE', source)
        self.assertIn('ZENOVA_APT_SIGNING_FINGERPRINT', source)
        self.assertIn('ZENOVA_APT_SIGNING_KEY_PASSPHRASE', source)
        self.assertIn('actual_fingerprint', source)
        self.assertIn('InRelease', source)
        self.assertIn('Release.gpg', source)
        self.assertIn('apt-ftparchive', source)
        self.assertNotIn('trusted=yes', source)

    def test_github_workflow_does_not_depend_on_gitlab(self):
        workflow = (ROOT / ".github/workflows/ci.yml").read_text()
        self.assertIn("pull_request:", workflow)
        self.assertIn("python3 -m unittest discover -s tests -v", workflow)
        self.assertIn("scripts/build-zenova-deb.sh", workflow)
        self.assertNotIn("gitlab.com", workflow.lower())


if __name__ == "__main__":
    unittest.main()

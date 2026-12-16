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

    def test_release_workflow_publishes_signed_apt_repository_to_dedicated_repo(self):
        workflow = (ROOT / ".github/workflows/release.yml").read_text()
        for required in (
            "tags:",
            "ZENOVA_APT_SIGNING_KEY_B64",
            "ZENOVA_APT_SIGNING_KEY_PASSPHRASE",
            "ZENOVA_APT_SIGNING_FINGERPRINT",
            "ZENOVA_APT_PUBLIC_KEY_B64",
            "peaceiris/actions-gh-pages@v4",
            "external_repository: Isaacog12/zenova-apt",
            "publish_branch: gh-pages",
            "publish_dir: ./public",
            "ZENOVA_APT_DEPLOY_TOKEN",
            "build-signed-apt-repository.sh",
            "gh release create",
            "apt/dists/stable/InRelease",
        ):
            self.assertIn(required, workflow)
        self.assertNotIn("actions/upload-pages-artifact@v3", workflow)
        self.assertNotIn("actions/deploy-pages@v4", workflow)
        self.assertNotIn("trusted=yes", workflow)

    def test_updater_installs_only_reviewed_packages_without_removals(self):
        source = (ROOT / "config/includes.chroot/usr/lib/zenova/update_manager.py").read_text()
        self.assertIn("self.reviewed_packages", source)
        self.assertIn('"--no-remove"', source)
        self.assertIn('"--only-upgrade"', source)
        self.assertIn('"--no-install-recommends"', source)
        self.assertNotIn('"upgrade", "-y"', source)

    def test_local_iso_builder_validates_and_embeds_update_trust_before_build(self):
        script = (ROOT / "scripts/build-zenova-iso.sh").read_text()
        self.assertIn("bash scripts/configure-zenova-apt-source.sh", script)
        self.assertIn("bash scripts/validate-desktop.sh", script)
        self.assertIn("bash scripts/validate-security.sh", script)
        self.assertIn("python3 -m unittest discover -s tests -v", script)
        self.assertLess(script.index("bash scripts/configure-zenova-apt-source.sh"), script.index("bash scripts/build-zenova-deb.sh"))
        self.assertIn("desktop-file-validate", script)
        self.assertIn("gpg", script)
        self.assertIn("minimum_gib_num", script)
        self.assertIn('output_dir="$(cd "$output_dir" && pwd)"', script)

    def test_gitlab_builds_iso_before_publishing_signed_apt_archive(self):
        pipeline = (ROOT / ".gitlab-ci.yml").read_text()
        self.assertRegex(pipeline, r"stages:\s+- validate\s+- build\s+- publish")
        self.assertIn("publish-apt:", pipeline)
        self.assertIn("stage: build", pipeline)
        self.assertIn("stage: publish", pipeline)
        self.assertIn('PACKAGE_VERSION="${CI_COMMIT_TAG#v}"', pipeline)
        self.assertIn("ZENOVA_APT_DEPLOY_TOKEN", pipeline)
        self.assertIn("git push --force https://github.com/Isaacog12/zenova-apt.git HEAD:gh-pages", pipeline)
        self.assertNotIn("pages: true", pipeline)
        build_section = pipeline.split("build-iso:", 1)[1].split("publish-apt:", 1)[0]
        self.assertNotIn("dists/stable/InRelease", build_section)
        self.assertIn("unsquashfs -t -strict-errors", (ROOT / "scripts/validate-live-iso.sh").read_text())

    def test_github_workflow_does_not_depend_on_gitlab(self):
        workflow = (ROOT / ".github/workflows/ci.yml").read_text()
        self.assertIn("pull_request:", workflow)
        self.assertIn("python3 -m unittest discover -s tests -v", workflow)
        self.assertIn("scripts/build-zenova-deb.sh", workflow)
        self.assertNotIn("gitlab.com", workflow.lower())


if __name__ == "__main__":
    unittest.main()

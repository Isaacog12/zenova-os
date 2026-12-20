"""Tests for the network- and GTK-independent update helpers."""
import hashlib
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch
from urllib.error import URLError

MODULE_PATH = (Path(__file__).resolve().parents[1] /
               "config/includes.chroot/usr/lib/zenova/update_core.py")
SPEC = importlib.util.spec_from_file_location("zenova_update_core", MODULE_PATH)
CORE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CORE)


class UpdateCoreTests(unittest.TestCase):
    def test_version_compare_uses_debian_ordering(self):
        self.assertTrue(CORE.is_newer_version("1.0.9", "1.0.8"))
        self.assertFalse(CORE.is_newer_version("1.0.8", "1.0.9"))
        self.assertFalse(CORE.is_newer_version("1.0.9", "1.0.9"))

    def test_sha256_accepts_matching_digest(self):
        payload = b"zenova update package"
        self.assertTrue(CORE.verify_sha256(payload, hashlib.sha256(payload).hexdigest()))

    def test_sha256_rejects_corrupted_payload_and_malformed_digest(self):
        payload = b"zenova update package"
        digest = hashlib.sha256(payload).hexdigest()
        self.assertFalse(CORE.verify_sha256(payload + b"corrupt", digest))
        self.assertFalse(CORE.verify_sha256(payload, "not-a-digest"))

    def test_release_network_failure_is_reported(self):
        request = object()
        with patch.object(CORE.urllib.request, "urlopen",
                          side_effect=URLError("offline")):
            with self.assertRaises(URLError):
                CORE.fetch_release_json(request)


if __name__ == "__main__":
    unittest.main()

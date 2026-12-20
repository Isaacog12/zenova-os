"""Tests for the network- and GTK-independent update helpers."""
import hashlib
import unittest
from unittest.mock import patch
from urllib.error import URLError

from config.includes.chroot.usr.lib.zenova.update_core import (
    fetch_release_json, is_newer_version, verify_sha256,
)


class UpdateCoreTests(unittest.TestCase):
    def test_version_compare_uses_debian_ordering(self):
        self.assertTrue(is_newer_version("1.0.9", "1.0.8"))
        self.assertFalse(is_newer_version("1.0.8", "1.0.9"))
        self.assertFalse(is_newer_version("1.0.9", "1.0.9"))

    def test_sha256_accepts_matching_digest(self):
        payload = b"zenova update package"
        self.assertTrue(verify_sha256(payload, hashlib.sha256(payload).hexdigest()))

    def test_sha256_rejects_corrupted_payload_and_malformed_digest(self):
        payload = b"zenova update package"
        digest = hashlib.sha256(payload).hexdigest()
        self.assertFalse(verify_sha256(payload + b"corrupt", digest))
        self.assertFalse(verify_sha256(payload, "not-a-digest"))

    def test_release_network_failure_is_reported(self):
        request = object()
        with patch("config.includes.chroot.usr.lib.zenova.update_core.urllib.request.urlopen",
                   side_effect=URLError("offline")):
            with self.assertRaises(URLError):
                fetch_release_json(request)


if __name__ == "__main__":
    unittest.main()

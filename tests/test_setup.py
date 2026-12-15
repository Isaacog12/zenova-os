import unittest
from unittest.mock import patch

from installer.setup import SetupError, build_setup_summary, validate_account


class AccountSetupTests(unittest.TestCase):
    def test_valid_account_normalizes_username_and_trims_name(self):
        account = validate_account("  Ada Lovelace  ", "Ada_1", "correct horse battery staple", "correct horse battery staple")
        self.assertEqual(account.full_name, "Ada Lovelace")
        self.assertEqual(account.username, "ada_1")

    def test_rejects_invalid_username(self):
        with self.assertRaises(SetupError):
            validate_account("Ada", "1bad name", "long enough password", "long enough password")

    def test_rejects_short_or_mismatched_password(self):
        with self.assertRaises(SetupError):
            validate_account("Ada", "ada", "short", "short")
        with self.assertRaises(SetupError):
            validate_account("Ada", "ada", "long enough password", "different password")

    def test_summary_never_contains_password(self):
        with patch("installer.setup.Path.exists", return_value=False):
            summary = build_setup_summary(
                full_name="Ada Lovelace", username="ada",
                password="correct horse battery staple",
                confirmation="correct horse battery staple",
                timezone="Africa/Lagos", network={"connected": False}, hardware={"cpu": "test"},
            )
        self.assertNotIn("correct horse battery staple", repr(summary))
        self.assertFalse(summary["password"]["stored_in_summary"])
        self.assertEqual(summary["execution_status"], "PREVIEW_ONLY")

    def test_rejects_malformed_timezone(self):
        with self.assertRaises(SetupError):
            build_setup_summary(
                full_name="Ada", username="ada", password="correct horse battery staple",
                confirmation="correct horse battery staple", timezone="../etc/passwd",
                network={}, hardware={},
            )


if __name__ == "__main__":
    unittest.main()

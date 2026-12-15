from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
SPEC = spec_from_file_location("zenova_secret_scanner", ROOT / "scripts/check-secrets.py")
SCANNER = module_from_spec(SPEC)
SPEC.loader.exec_module(SCANNER)


class SecretScannerTests(unittest.TestCase):
    def test_detects_a_synthetic_github_token(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            token = "ghp_" + ("A" * 35)
            (root / "sample.txt").write_text("credential=" + token)
            self.assertEqual(SCANNER.scan_tree(root), [("sample.txt", "github-token")])

    def test_does_not_flag_repository_variable_names(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "sample.txt").write_text("ZENOVA_APT_SIGNING_KEY_B64 is a secret name, not a key.")
            self.assertEqual(SCANNER.scan_tree(root), [])


if __name__ == "__main__":
    unittest.main()

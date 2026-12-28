import tempfile
import unittest
from pathlib import Path

from core.identity.identity_loader import _safe_load_json


class IdentityLoaderIntegrityTests(unittest.TestCase):
    def test_invalid_utf8_falls_back_without_crashing(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "identity.json"
            path.write_bytes(b'{"name": "\xff"}')

            self.assertEqual(_safe_load_json(str(path)), {})

    def test_non_object_json_falls_back_to_empty_mapping(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "identity.json"
            path.write_text("[]", encoding="utf-8")

            self.assertEqual(_safe_load_json(str(path)), {})


if __name__ == "__main__":
    unittest.main()

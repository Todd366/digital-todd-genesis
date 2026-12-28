import json
import tempfile
import unittest
from pathlib import Path

from core.identity.genesis_identity import GenesisIdentity


class GenesisIdentityIntegrityTests(unittest.TestCase):
    def test_corrupt_existing_identity_is_not_replaced(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "genesis_identity.json"
            original = b'{"genesis_id": broken'
            path.write_bytes(original)

            with self.assertRaisesRegex(RuntimeError, "replacement identity was not generated"):
                GenesisIdentity(str(path))

            self.assertEqual(path.read_bytes(), original)

    def test_invalid_utf8_existing_identity_is_not_replaced(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "genesis_identity.json"
            original = b'{"genesis_id": "\xff"}'
            path.write_bytes(original)

            with self.assertRaises(RuntimeError):
                GenesisIdentity(str(path))

            self.assertEqual(path.read_bytes(), original)

    def test_missing_identity_creates_valid_genesis_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "genesis_identity.json"

            identity = GenesisIdentity(str(path))

            saved = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(saved["genesis_id"], identity.get("genesis_id"))
            self.assertEqual(saved["instance_id"], identity.get("instance_id"))
            self.assertTrue(saved["canonical_identity"])


if __name__ == "__main__":
    unittest.main()

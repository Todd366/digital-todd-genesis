import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import core.genesis_state.bridge as bridge


class GenesisBridgeIdentityTests(unittest.TestCase):
    def test_corrupt_legacy_identity_does_not_create_new_genesis_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            legacy = root / "legacy.json"
            genesis_id = root / "genesis_id.txt"
            legacy.write_bytes(b'{"genesis_id": broken')

            with (
                patch.object(bridge, "_LEGACY_IDENTITY_PATH", legacy),
                patch.object(bridge, "_GENESIS_ID_PATH", genesis_id),
            ):
                with self.assertRaisesRegex(RuntimeError, "new genesis ID will not be generated"):
                    bridge.get_genesis_id()

            self.assertFalse(genesis_id.exists())
            self.assertEqual(legacy.read_bytes(), b'{"genesis_id": broken')

    def test_valid_legacy_identity_is_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            legacy = root / "legacy.json"
            genesis_id = root / "genesis_id.txt"
            legacy.write_text(
                json.dumps({"genesis_id": "canonical-genesis-id"}),
                encoding="utf-8",
            )

            with (
                patch.object(bridge, "_LEGACY_IDENTITY_PATH", legacy),
                patch.object(bridge, "_GENESIS_ID_PATH", genesis_id),
            ):
                self.assertEqual(
                    bridge.get_genesis_id(),
                    "canonical-genesis-id",
                )

            self.assertEqual(
                genesis_id.read_text(encoding="utf-8"),
                "canonical-genesis-id",
            )

    def test_corrupt_local_genesis_id_recovers_from_valid_legacy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            legacy = root / "legacy.json"
            genesis_id = root / "genesis_id.txt"
            legacy.write_text(
                json.dumps({"genesis_id": "canonical-genesis-id"}),
                encoding="utf-8",
            )
            genesis_id.write_bytes(b"\\xff")

            with (
                patch.object(bridge, "_LEGACY_IDENTITY_PATH", legacy),
                patch.object(bridge, "_GENESIS_ID_PATH", genesis_id),
            ):
                self.assertEqual(
                    bridge.get_genesis_id(),
                    "canonical-genesis-id",
                )

            self.assertEqual(
                genesis_id.read_text(encoding="utf-8"),
                "canonical-genesis-id",
            )

    def test_empty_existing_genesis_id_is_not_replaced_without_legacy(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            legacy = root / "missing-legacy.json"
            genesis_id = root / "genesis_id.txt"
            genesis_id.write_text("", encoding="utf-8")

            with (
                patch.object(bridge, "_LEGACY_IDENTITY_PATH", legacy),
                patch.object(bridge, "_GENESIS_ID_PATH", genesis_id),
            ):
                with self.assertRaisesRegex(RuntimeError, "empty"):
                    bridge.get_genesis_id()

            self.assertEqual(genesis_id.read_text(encoding="utf-8"), "")


if __name__ == "__main__":
    unittest.main()

import json
import tempfile
import unittest
from pathlib import Path

from core.self_model.persistent_self_model import PersistentSelfModel


class PersistentSelfModelIntegrityTests(unittest.TestCase):
    def test_corrupt_self_model_blocks_update_and_preserves_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "self_model.json"
            original = b'{"state": broken'
            path.write_bytes(original)

            model = PersistentSelfModel(str(path))
            self.assertTrue(model.write_blocked)
            self.assertTrue(model.load_errors)

            with self.assertRaisesRegex(RuntimeError, "writes are blocked"):
                model.update(state="active")

            self.assertEqual(path.read_bytes(), original)
            self.assertEqual(model.state["state"], "idle")

    def test_invalid_utf8_self_model_blocks_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "self_model.json"
            original = b'{"state": "\xff"}'
            path.write_bytes(original)

            model = PersistentSelfModel(str(path))
            self.assertTrue(model.write_blocked)
            with self.assertRaises(RuntimeError):
                model.increment_cycles()
            self.assertEqual(path.read_bytes(), original)

    def test_invalid_self_model_shape_blocks_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "self_model.json"
            original = b'[]'
            path.write_bytes(original)

            model = PersistentSelfModel(str(path))
            self.assertTrue(model.write_blocked)

            with self.assertRaises(RuntimeError):
                model.increment_cycles()

            self.assertEqual(path.read_bytes(), original)
            self.assertEqual(model.state["total_cycles"], 0)

    def test_valid_self_model_still_updates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "self_model.json"
            model = PersistentSelfModel(str(path))

            model.update(state="active")

            saved = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(saved["state"], "active")
            self.assertEqual(saved["total_cycles"], 0)


if __name__ == "__main__":
    unittest.main()

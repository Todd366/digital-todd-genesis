import json
import tempfile
import unittest
from pathlib import Path

from core.reality.prediction_engine import PredictionEngine


class PredictionEngineIntegrityTests(unittest.TestCase):
    def test_update_preserves_all_valid_records(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "predictions.jsonl"
            engine = PredictionEngine(str(path))
            first = engine.create("h1", "first prediction", 0.7)
            second = engine.create("h2", "second prediction", 0.6)

            updated = engine.update(first["id"], status="confirmed")

            records = engine.all()
            self.assertEqual(len(records), 2)
            self.assertEqual(updated["status"], "confirmed")
            self.assertEqual(records[1]["id"], second["id"])

    def test_corrupt_history_blocks_rewrite_and_preserves_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "predictions.jsonl"
            engine = PredictionEngine(str(path))
            first = engine.create("h1", "first prediction", 0.7)
            original = path.read_bytes() + b"invalid-json\n"
            path.write_bytes(original)

            with self.assertRaisesRegex(RuntimeError, "updates are blocked"):
                engine.update(first["id"], status="confirmed")

            self.assertEqual(path.read_bytes(), original)
            self.assertTrue(engine.read_errors)

    def test_invalid_utf8_is_reported_and_blocks_rewrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "predictions.jsonl"
            engine = PredictionEngine(str(path))
            first = engine.create("h1", "first prediction", 0.7)
            original = path.read_bytes() + b"\xff\n"
            path.write_bytes(original)

            with self.assertRaises(RuntimeError):
                engine.update(first["id"], status="confirmed")

            self.assertEqual(path.read_bytes(), original)
            self.assertIn("invalid UTF-8", engine.read_errors[0]["error"])


if __name__ == "__main__":
    unittest.main()

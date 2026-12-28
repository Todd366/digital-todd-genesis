import json
import tempfile
import unittest
from pathlib import Path

from core.cognition.hypothesis_engine import HypothesisEngine


class HypothesisEngineIntegrityTests(unittest.TestCase):
    def test_update_uses_atomic_rewrite_and_preserves_other_hypotheses(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "hypotheses.jsonl"
            engine = HypothesisEngine(str(path))
            first = engine.create("first hypothesis")
            second = engine.create("second hypothesis")

            updated = engine.update_confidence(
                first["id"],
                0.9,
                "new supporting evidence",
            )

            records = engine.all()
            self.assertEqual(len(records), 2)
            self.assertEqual(updated["confidence"], 0.9)
            self.assertEqual(records[1]["id"], second["id"])

    def test_malformed_history_blocks_rewrite_and_preserves_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "hypotheses.jsonl"
            engine = HypothesisEngine(str(path))
            first = engine.create("first hypothesis")
            original = path.read_bytes() + b"invalid-json\n"
            path.write_bytes(original)

            with self.assertRaisesRegex(RuntimeError, "updates are blocked"):
                engine.update_confidence(
                    first["id"],
                    0.9,
                    "new evidence",
                )

            self.assertEqual(path.read_bytes(), original)
            self.assertTrue(engine.read_errors)
            self.assertTrue(engine.write_blocked)

    def test_invalid_utf8_history_blocks_merge(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "hypotheses.jsonl"
            engine = HypothesisEngine(str(path))
            engine.create("first hypothesis")
            original = path.read_bytes() + b"\xff\n"
            path.write_bytes(original)

            with self.assertRaisesRegex(RuntimeError, "merging is blocked"):
                engine.merge_duplicates()

            self.assertEqual(path.read_bytes(), original)
            self.assertIn("invalid UTF-8", engine.read_errors[0]["error"])

    def test_valid_legacy_records_migrate_without_loss(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "hypotheses.jsonl"
            legacy = {"statement": "legacy hypothesis", "confidence": 0.6}
            path.write_text(json.dumps(legacy) + "\n", encoding="utf-8")

            engine = HypothesisEngine(str(path))
            records = engine.all()

            self.assertEqual(len(records), 1)
            self.assertEqual(records[0]["statement"], "legacy hypothesis")
            self.assertTrue(records[0]["id"])
            self.assertFalse(engine.write_blocked)
            saved = json.loads(path.read_text(encoding="utf-8").strip())
            self.assertEqual(saved["id"], records[0]["id"])


if __name__ == "__main__":
    unittest.main()

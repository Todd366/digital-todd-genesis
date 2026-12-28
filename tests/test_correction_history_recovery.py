import json
import tempfile
import unittest
from pathlib import Path

from core.self_correction.correction_engine import SelfCorrectionEngine


class CorrectionHistoryRecoveryTests(unittest.TestCase):
    def test_valid_corrections_survive_invalid_utf8_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "corrections.jsonl"
            first = {"original_belief": "A", "corrected_belief": "B"}
            second = {"original_belief": "C", "corrected_belief": "D"}
            path.write_bytes(
                json.dumps(first).encode("utf-8")
                + b"\n\xff\n"
                + json.dumps(second).encode("utf-8")
                + b"\n"
            )

            engine = SelfCorrectionEngine(str(path))
            corrections = engine.load_corrections()

            self.assertEqual(corrections, [first, second])
            self.assertEqual(engine.read_errors[0]["line"], 2)
            self.assertIn("invalid UTF-8", engine.read_errors[0]["error"])
            self.assertEqual(
                engine.statistics()["read_errors"][0]["line"],
                2,
            )


if __name__ == "__main__":
    unittest.main()

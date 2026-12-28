import json
import tempfile
import unittest
from pathlib import Path

from core.reality.prediction_ledger import PredictionLedger


class PredictionLedgerRecoveryTests(unittest.TestCase):
    def test_valid_predictions_survive_invalid_utf8_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "predictions.jsonl"
            first = {"prediction_id": "p1", "outcome": "confirmed", "confidence_before": 0.8}
            second = {"prediction_id": "p2", "outcome": "contradicted", "confidence_before": 0.6}
            path.write_bytes(
                json.dumps(first).encode("utf-8")
                + b"\n\xff\n"
                + json.dumps(second).encode("utf-8")
                + b"\n"
            )

            ledger = PredictionLedger(str(path))
            records = ledger.all()

            self.assertEqual(records, [first, second])
            self.assertEqual(ledger.read_errors[0]["line"], 2)
            self.assertIn("invalid UTF-8", ledger.read_errors[0]["error"])

    def test_calibration_exposes_malformed_record_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "predictions.jsonl"
            path.write_text('{"outcome": "confirmed", "confidence_before": 0.8}\ninvalid\n', encoding="utf-8")

            ledger = PredictionLedger(str(path))
            result = ledger.calibration()

            self.assertEqual(result["total_predictions"], 1)
            self.assertEqual(result["read_errors"][0]["line"], 2)


if __name__ == "__main__":
    unittest.main()

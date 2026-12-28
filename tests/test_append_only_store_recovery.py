import json
import tempfile
import unittest
from pathlib import Path

from core.cognitive_ledger import CognitiveEntry, CognitiveLedger
from core.cognitive_state import CognitiveState, CognitiveStateStore


class AppendOnlyStoreRecoveryTests(unittest.TestCase):
    def test_ledger_skips_malformed_records_and_preserves_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ledger.jsonl"
            first = CognitiveEntry(entry_type="observation", content="first")
            second = CognitiveEntry(entry_type="observation", content="second")
            original = (
                json.dumps(first.to_dict()) + "\n"
                "{malformed json\n"
                + json.dumps(second.to_dict()) + "\n"
            )
            path.write_text(original, encoding="utf-8")

            ledger = CognitiveLedger(str(path))
            entries = ledger.all_entries()

            self.assertEqual(
                [item.content for item in entries],
                ["first", "second"],
                ledger.read_errors,
            )
            self.assertEqual(ledger.read_errors[0]["line"], 2)
            self.assertEqual(path.read_text(encoding="utf-8"), original)

    def test_ledger_reports_non_object_and_incomplete_records(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ledger.jsonl"
            path.write_text('[]\n{"entry_type":"observation"}\n', encoding="utf-8")

            ledger = CognitiveLedger(str(path))
            self.assertEqual(ledger.all_entries(), [])
            self.assertEqual([item["line"] for item in ledger.read_errors], [1, 2])

    def test_ledger_skips_records_with_invalid_field_types(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ledger.jsonl"
            first = CognitiveEntry(entry_type="observation", content="first")
            second = CognitiveEntry(entry_type="observation", content="second")
            invalid = {
                "entry_type": "observation",
                "content": "invalid confidence",
                "confidence": "high",
            }
            path.write_text(
                json.dumps(first.to_dict()) + "\n"
                + json.dumps(invalid) + "\n"
                + json.dumps(second.to_dict()) + "\n",
                encoding="utf-8",
            )

            ledger = CognitiveLedger(str(path))
            entries = ledger.all_entries()

            self.assertEqual(
                [entry.content for entry in entries],
                ["first", "second"],
            )
            self.assertEqual(ledger.read_errors[0]["line"], 2)
            self.assertIn("confidence", ledger.read_errors[0]["error"])

    def test_state_store_skips_malformed_records_and_preserves_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "states.jsonl"
            first = CognitiveState(subject="BSTM", current_understanding="first")
            second = CognitiveState(subject="BSTM", current_understanding="second")
            original = (
                json.dumps(first.to_dict()) + "\n"
                "not-json\n"
                + json.dumps(second.to_dict()) + "\n"
            )
            path.write_text(original, encoding="utf-8")

            store = CognitiveStateStore(str(path))
            states = store.all_states()

            self.assertEqual(
                [item.current_understanding for item in states],
                ["first", "second"],
            )
            self.assertEqual(store.read_errors[0]["line"], 2)
            self.assertEqual(path.read_text(encoding="utf-8"), original)

    def test_ledger_recovers_valid_records_around_invalid_utf8(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ledger.jsonl"
            first = CognitiveEntry(entry_type="observation", content="first")
            second = CognitiveEntry(entry_type="observation", content="second")
            path.write_bytes(
                json.dumps(first.to_dict()).encode("utf-8")
                + b"\n\xff\n"
                + json.dumps(second.to_dict()).encode("utf-8")
                + b"\n"
            )

            ledger = CognitiveLedger(str(path))
            entries = ledger.all_entries()

            self.assertEqual([item.content for item in entries], ["first", "second"])
            self.assertEqual(ledger.read_errors[0]["line"], 2)
            self.assertIn("invalid UTF-8", ledger.read_errors[0]["error"])

    def test_state_store_recovers_valid_records_around_invalid_utf8(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "states.jsonl"
            first = CognitiveState(subject="BSTM", current_understanding="first")
            second = CognitiveState(subject="BSTM", current_understanding="second")
            path.write_bytes(
                json.dumps(first.to_dict()).encode("utf-8")
                + b"\n\xff\n"
                + json.dumps(second.to_dict()).encode("utf-8")
                + b"\n"
            )

            store = CognitiveStateStore(str(path))
            states = store.all_states()

            self.assertEqual(
                [item.current_understanding for item in states],
                ["first", "second"],
            )
            self.assertEqual(store.read_errors[0]["line"], 2)
            self.assertIn("invalid UTF-8", store.read_errors[0]["error"])

    def test_latest_state_uses_last_valid_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "states.jsonl"
            first = CognitiveState(subject="BSTM", current_understanding="first")
            path.write_text(
                json.dumps(first.to_dict()) + "\ninvalid\n",
                encoding="utf-8",
            )

            store = CognitiveStateStore(str(path))
            latest = store.latest_for("BSTM")

            self.assertEqual(latest.current_understanding, "first")
            self.assertEqual(store.read_errors[0]["line"], 2)


if __name__ == "__main__":
    unittest.main()

import json
import tempfile
import unittest
from pathlib import Path

from core.cognitive_state.state import CognitiveState
from core.cognitive_state.store import CognitiveStateStore


class CognitiveStateStoreIntegrityTests(unittest.TestCase):
    def test_invalid_field_types_are_skipped_with_line_diagnostics(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "states.jsonl"
            invalid = {
                "state_id": "bad-state",
                "subject": "Digital Todd",
                "revision_count": "many",
            }
            valid = CognitiveState(
                subject="Digital Mall",
                current_understanding="Provisional project understanding.",
                epistemic_status="provisional",
                confidence=0.7,
            ).to_dict()
            path.write_text(
                json.dumps(invalid) + "\n" + json.dumps(valid) + "\n",
                encoding="utf-8",
            )

            store = CognitiveStateStore(str(path))
            states = store.all_states()

            self.assertEqual(len(states), 1)
            self.assertEqual(states[0].subject, "Digital Mall")
            self.assertEqual(store.read_errors[0]["line"], 1)
            self.assertIn("revision_count", store.read_errors[0]["error"])

    def test_valid_state_history_remains_appendable(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "states.jsonl"
            store = CognitiveStateStore(str(path))
            state = CognitiveState(
                subject="Digital Todd",
                current_understanding="Provisional understanding.",
                epistemic_status="provisional",
                confidence=0.6,
            )

            store.save(state)

            loaded = store.latest_for("Digital Todd")
            self.assertEqual(loaded.state_id, state.state_id)


if __name__ == "__main__":
    unittest.main()

import json
import tempfile
import unittest
from pathlib import Path

from core.conversation.thread_memory import ThreadMemory


class ThreadMemoryRecoveryTests(unittest.TestCase):
    def test_prior_session_recovers_valid_turns_around_invalid_utf8(self):
        with tempfile.TemporaryDirectory() as tmp:
            prior = Path(tmp) / "20261228_220000_100.jsonl"
            first = {"seq": 1, "user": "first", "assistant": "reply one", "route": "chat"}
            second = {"seq": 2, "user": "second", "assistant": "reply two", "route": "chat"}
            prior.write_bytes(
                json.dumps(first).encode("utf-8")
                + b"\n\xff\n"
                + json.dumps(second).encode("utf-8")
                + b"\n"
            )

            memory = ThreadMemory(
                session_id="current-session",
                directory=tmp,
            )
            turns, session_id = memory.previous_session_turns()

            self.assertEqual(session_id, prior.stem)
            self.assertEqual([turn["user"] for turn in turns], ["first", "second"])
            self.assertEqual(memory.read_errors[0]["line"], 2)

    def test_prior_session_skips_malformed_non_object_records(self):
        with tempfile.TemporaryDirectory() as tmp:
            prior = Path(tmp) / "older.jsonl"
            prior.write_text(
                '{"user": "valid", "assistant": "reply"}\n[]\n',
                encoding="utf-8",
            )

            memory = ThreadMemory(session_id="current", directory=tmp)
            turns, session_id = memory.previous_session_turns()

            self.assertEqual(session_id, "older")
            self.assertEqual([turn["user"] for turn in turns], ["valid"])
            self.assertEqual(memory.read_errors[0]["line"], 2)


if __name__ == "__main__":
    unittest.main()

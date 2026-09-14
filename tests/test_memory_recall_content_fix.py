"""
Regression test for patch 030 -- third instance of the
entry.content bug, found on a systematic audit of every branch
in answer(). "What do you remember" showed entry.content (the
orchestrator's own past canned respond() template output) instead
of entry.subject (the actual past user message).
"""

import sys
import types
import unittest

if "yfinance" not in sys.modules:
    sys.modules["yfinance"] = types.ModuleType("yfinance")

from unittest.mock import patch, MagicMock


def make_engine():
    with patch(
        "core.intelligence.model_bridge.ModelBridge.connect",
        return_value=True,
    ), patch(
        "core.intelligence.model_bridge.ModelBridge.set_speaker",
        return_value=None,
    ):
        from runtime.conversation.engine import ConversationEngine
        return ConversationEngine(speaker_name="Todd", is_todd=True)


class TestMemoryRecallUsesRealTopics(unittest.TestCase):

    def test_uses_subject_not_content(self):
        eng = make_engine()
        eng.model_bridge.speaker = MagicMock(
            is_todd=True, name="Todd"
        )
        entry = MagicMock(
            subject="what is BSTM",
            content="I recognise this as a goal or creation "
            "intention.",
        )
        eng.search_memory = MagicMock(return_value=[entry])
        eng.search_states = MagicMock(return_value=[])

        response = eng.answer("what do you remember")

        self.assertIn("what is BSTM", response)
        self.assertNotIn("goal or creation intention", response)

    def test_deduplicates_repeated_subjects(self):
        eng = make_engine()
        eng.model_bridge.speaker = MagicMock(
            is_todd=True, name="Todd"
        )
        entries = [
            MagicMock(subject="what is BSTM", content="x"),
            MagicMock(subject="what is BSTM", content="y"),
        ]
        eng.search_memory = MagicMock(return_value=entries)
        eng.search_states = MagicMock(return_value=[])

        response = eng.answer("what do you know")

        self.assertEqual(response.count("what is BSTM"), 1)

    def test_no_memories_falls_through_to_model(self):
        eng = make_engine()
        eng.model_bridge.speaker = MagicMock(
            is_todd=True, name="Todd"
        )
        eng.search_memory = MagicMock(return_value=[])
        eng.search_states = MagicMock(return_value=[])
        eng.cognitive_response = MagicMock(
            return_value="a real cognitive answer"
        )

        response = eng.answer("what do you remember")

        eng.cognitive_response.assert_called()


if __name__ == "__main__":
    unittest.main()

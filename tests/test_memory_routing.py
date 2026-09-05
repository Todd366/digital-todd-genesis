"""
Regression test for patch 019 -- the real root cause behind what
looked like an intermittent "generic fallback" bug.

"tell me about X" was routed into the memory-question branch,
which searches the cognitive ledger by word overlap and displays
entry.content -- which is the ORCHESTRATOR'S OWN past canned
respond() output, not the past user message (that's stored
separately as entry.subject). Net effect: ordinary questions like
"tell me about the trading department" never reached the model or
the knowledge-library RAG pipeline at all, deterministically,
every time -- they got hijacked into printing unrelated past
internal template fragments as if they were memory.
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


class TestTellMeAboutDoesNotHijackRouting(unittest.TestCase):

    def test_tell_me_about_does_not_call_search_memory(self):
        eng = make_engine()
        eng.model_bridge.speaker = MagicMock(
            is_todd=True, name="Todd"
        )
        eng.search_memory = MagicMock(return_value=[])
        eng.cognitive_response = MagicMock(
            return_value="a real cognitive response"
        )

        eng.answer("hi buddy tell me about trading department")

        eng.search_memory.assert_not_called()
        eng.cognitive_response.assert_called()

    def test_what_do_you_remember_still_uses_memory_search(self):
        eng = make_engine()
        eng.model_bridge.speaker = MagicMock(
            is_todd=True, name="Todd"
        )
        eng.search_memory = MagicMock(return_value=[])
        eng.search_states = MagicMock(return_value=[])

        eng.answer("what do you remember")

        eng.search_memory.assert_called()

    def test_what_do_you_know_still_uses_memory_search(self):
        eng = make_engine()
        eng.model_bridge.speaker = MagicMock(
            is_todd=True, name="Todd"
        )
        eng.search_memory = MagicMock(return_value=[])
        eng.search_states = MagicMock(return_value=[])

        eng.answer("what do you know")

        eng.search_memory.assert_called()


if __name__ == "__main__":
    unittest.main()

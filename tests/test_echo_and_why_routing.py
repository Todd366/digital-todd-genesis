"""
Regression tests for patches 021 + 022.

021: "why" questions were routed by text.startswith("why") into a
raw ledger-content dump when no reasoning state existed -- same
architectural bug as patch 019 (entry.content is the
orchestrator's own past canned output, not real knowledge).

022: the model sometimes echoed the user's own message back
verbatim as its "response" (live-tested, Todd called it out
directly). _clean_model_output() had no check for this.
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


class TestWhyQuestionRouting(unittest.TestCase):

    def test_why_with_no_reasoning_state_falls_through_to_model(self):
        eng = make_engine()
        eng.model_bridge.speaker = MagicMock(
            is_todd=True, name="Todd"
        )
        eng.search_states = MagicMock(return_value=[])
        eng.search_memory = MagicMock(
            return_value=[MagicMock(content="unrelated ledger text")]
        )
        eng.cognitive_response = MagicMock(
            return_value="a real cognitive answer"
        )

        response = eng.answer("why?")

        eng.cognitive_response.assert_called()
        self.assertEqual(response, "a real cognitive answer")
        self.assertNotIn("Relevant memory", response)

    def test_why_with_reasoning_state_still_uses_it(self):
        eng = make_engine()
        eng.model_bridge.speaker = MagicMock(
            is_todd=True, name="Todd"
        )
        fake_state = MagicMock(
            current_understanding="some understanding",
            confidence=0.8,
        )
        eng.search_states = MagicMock(return_value=[fake_state])

        response = eng.answer("why is that")

        self.assertIn("some understanding", response)


class TestEchoDetection(unittest.TestCase):

    def test_exact_echo_detected(self):
        eng = make_engine()
        self.assertTrue(
            eng._is_echo(
                "ok fair what else do you understand",
                "ok fair what else do you understand",
            )
        )

    def test_case_and_whitespace_insensitive(self):
        eng = make_engine()
        self.assertTrue(
            eng._is_echo(
                "  OK Fair   What Else Do You Understand  ",
                "ok fair what else do you understand",
            )
        )

    def test_genuine_answer_not_flagged(self):
        eng = make_engine()
        self.assertFalse(
            eng._is_echo(
                "The trading department manages BSTM-X analysis.",
                "tell me about trading department",
            )
        )

    def test_empty_response_not_flagged_as_echo(self):
        eng = make_engine()
        self.assertFalse(eng._is_echo("", "hello"))


if __name__ == "__main__":
    unittest.main()

"""
Regression tests for patches 026 + 027 -- real within-session
conversational continuity.

Confirmed by reading the code: before these patches, self.history
only tracked the user's own past messages, that data was passed
into cognitive_broadcast.broadcast() and never read again, and
build_model_prompt() had zero reference to conversation history.
Every message was processed as if it were the first message of a
brand new conversation -- explaining disconnected follow-ups like
"so what does that mean" getting a totally unrelated response.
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


class TestTurnTracking(unittest.TestCase):

    def test_remember_turn_stores_pair(self):
        eng = make_engine()
        eng.remember_turn("hello", "hi there")
        self.assertEqual(len(eng.conversation_turns), 1)
        self.assertEqual(eng.conversation_turns[0]["user"], "hello")
        self.assertEqual(
            eng.conversation_turns[0]["assistant"], "hi there"
        )

    def test_capped_at_six_turns(self):
        eng = make_engine()
        for i in range(10):
            eng.remember_turn(f"msg {i}", f"resp {i}")
        self.assertEqual(len(eng.conversation_turns), 6)
        # oldest turns should be dropped, newest kept
        self.assertEqual(eng.conversation_turns[-1]["user"], "msg 9")

    def test_recent_conversation_text_formats_correctly(self):
        eng = make_engine()
        eng.remember_turn("what have you learned", "a real lesson")
        text = eng.recent_conversation_text(limit=3)
        self.assertIn("Todd: what have you learned", text)
        self.assertIn("You: a real lesson", text)

    def test_empty_history_returns_empty_string(self):
        eng = make_engine()
        self.assertEqual(eng.recent_conversation_text(), "")


class TestPromptIncludesHistory(unittest.TestCase):

    def test_followup_prompt_includes_previous_exchange(self):
        eng = make_engine()
        eng.remember_turn(
            "what have you learned so far",
            "A collection of departments is not automatically "
            "an ecosystem.",
        )
        trace = {
            "intent": "general",
            "workspace": {
                "concepts": [], "entities": [], "evidence": [],
                "confidence": 0.5, "uncertainty": 0.5,
                "reasoning_state": {},
            },
        }
        prompt = eng.build_model_prompt(
            "so what does that mean", trace
        )
        self.assertIn("Todd: what have you learned so far", prompt)
        self.assertIn("You: A collection of departments", prompt)
        self.assertIn("collection of departments", prompt)

    def test_no_history_omits_the_section_entirely(self):
        eng = make_engine()
        trace = {
            "intent": "general",
            "workspace": {
                "concepts": [], "entities": [], "evidence": [],
                "confidence": 0.5, "uncertainty": 0.5,
                "reasoning_state": {},
            },
        }
        prompt = eng.build_model_prompt("hello", trace)
        self.assertNotIn("You: ", prompt.split("Todd: hello")[0])

    def test_worst_case_history_plus_evidence_stays_in_budget(self):
        eng = make_engine()
        for i in range(6):
            eng.remember_turn(
                f"tell me about trading department {i}",
                "A collection of departments is not automatically "
                "an ecosystem. " * 2,
            )
        trace = {
            "intent": "trading_intelligence",
            "workspace": {
                "concepts": [
                    "trading", "department", "BSTM",
                    "signal", "analysis"
                ],
                "entities": [
                    {"name": "BSTM"},
                    {"name": "trading department"},
                ],
                "evidence": [{"content": "x" * 700}],
                "confidence": 0.6,
                "uncertainty": 0.4,
                "trading": {
                    "market_analysis": {
                        "signal": {
                            "symbol": "GC=F", "signal": "WAIT",
                            "bias": 0, "confidence": 40,
                            "price": 2400.0,
                        }
                    }
                },
                "reasoning_state": {
                    "confidence": 0.6, "uncertainty": 0.4
                },
            },
        }
        prompt = eng.build_model_prompt(
            "tell me about trading department", trace
        )
        budgeted = eng.model_bridge._enforce_prompt_budget(prompt)
        chatml = eng.model_bridge._build_chatml_prompt(budgeted)
        tokens = len(chatml) // 4
        budget = (
            eng.model_bridge.context_size
            - eng.model_bridge.max_tokens
        )
        self.assertGreater(budget - tokens, 50)


if __name__ == "__main__":
    unittest.main()

"""
Regression test for patches 012-015: the context-overflow bug
found live-testing patch 011 (knowledge-library RAG wiring).

A general-chat query with retrieved evidence measured ~33% over
the 768-token context budget, causing (in order, live on-device):
a garbage fallback response, an HTTP 400 from llama-server, then
a timeout. Patches 012-014 compacted the system prompt, the
trading-intent packet_text block, and evidence caps. Patch 015
adds a structural backstop in ModelBridge.generate() so no future
growth in any prompt section can reintroduce this class of bug.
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


class TestPromptBudgetBackstop(unittest.TestCase):

    def test_static_system_prompt_is_compact(self):
        eng = make_engine()
        eng.model_bridge.set_speaker("Guest", False)
        prompt = eng.model_bridge._runtime_system_prompt()
        self.assertLessEqual(len(prompt), 900)
        self.assertIn("not Todd", prompt)
        self.assertIn("Never speak as Todd", prompt)

    def test_evidence_is_dropped_before_history_and_current_request(self):
        eng = make_engine()
        bridge = eng.model_bridge
        prompt = (
            "Recent conversation:\nTodd: Explain the continuity architecture.\n"
            "You: It preserves identity and state history.\n\n"
            "Optional evidence:\n" + "irrelevant evidence " * 120
            + "\n\nCurrent message:\nTodd: Why does it preserve state?\nYou:"
        )
        result = bridge._enforce_prompt_budget(prompt)
        self.assertIn("Todd: Explain the continuity architecture.", result)
        self.assertIn("Why does it preserve state?", result)
        self.assertNotIn("Optional evidence:", result)

    def test_oversized_history_and_message_stay_inside_character_budget(self):
        eng = make_engine()
        bridge = eng.model_bridge
        prompt = (
            "Recent conversation:\n" + ("Todd: old detail\nYou: old response\n" * 100)
            + "\nCurrent message:\nTodd: " + ("current question " * 500) + "\nYou:"
        )
        result = bridge._enforce_prompt_budget(prompt)
        budget = int(
            max(bridge.context_size - bridge.max_tokens, 100) * 3.2
        ) - len(bridge._runtime_system_prompt()) - 100
        self.assertLessEqual(len(result), budget)
        self.assertIn("Current message:", result)
        self.assertIn("current message truncated", result)

    def test_adversarial_oversized_prompt_is_truncated_safely(self):
        eng = make_engine()
        bridge = eng.model_bridge
        budget_tokens = bridge.context_size - bridge.max_tokens

        fake_prompt = (
            "MESSAGE:\nwhat is BSTM\n\n"
            + "PADDING " * 2000
            + "\n\nUse the evidence provided. "
            "Do not invent unsupported facts."
        )

        result = bridge._enforce_prompt_budget(fake_prompt)
        chatml = bridge._build_chatml_prompt(result)
        estimated_tokens = len(chatml) // 4

        self.assertLess(len(result), len(fake_prompt))
        self.assertLess(
            estimated_tokens, budget_tokens,
            "truncated prompt still estimated over budget"
        )
        self.assertIn("what is BSTM", result[:100])
        self.assertTrue(
            result.rstrip().endswith(
                "Do not invent unsupported facts."
            )
        )

    def test_normal_sized_prompt_is_not_truncated(self):
        eng = make_engine()
        bridge = eng.model_bridge
        short_prompt = "MESSAGE:\nhello\n\nEnd of message."
        result = bridge._enforce_prompt_budget(short_prompt)
        self.assertEqual(result, short_prompt)

    def test_realistic_trading_intent_worst_case_fits_with_margin(self):
        eng = make_engine()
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
                            "symbol": "GC=F",
                            "signal": "WAIT",
                            "bias": 0,
                            "confidence": 40,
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
        estimated_tokens = len(chatml) // 4
        budget_tokens = (
            eng.model_bridge.context_size
            - eng.model_bridge.max_tokens
        )
        margin = budget_tokens - estimated_tokens
        self.assertGreater(
            margin, 50,
            f"margin too thin: {margin} estimated tokens"
        )


if __name__ == "__main__":
    unittest.main()

"""
Regression test for patch 029 -- the model prompt was feeding a
1.5B instruct model raw Python data-structure reprs and
bureaucratic field labels (INTENT/CONCEPTS/ENTITIES/EVIDENCE/
COGNITIVE CONFIDENCE/COGNITIVE UNCERTAINTY), which correlated
directly with robotic, data-processing-style responses
("I have processed your message and identified 0 entities").
This locks in the natural conversational format instead.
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


def base_trace(evidence=None, concepts=None, entities=None):
    return {
        "intent": "general",
        "workspace": {
            "concepts": concepts or [],
            "entities": entities or [],
            "evidence": evidence or [],
            "confidence": 0.5,
            "uncertainty": 0.5,
            "reasoning_state": {},
        },
    }


class TestNoRawDataStructuresInPrompt(unittest.TestCase):

    def test_no_bureaucratic_field_labels(self):
        eng = make_engine()
        prompt = eng.build_model_prompt("hello", base_trace())
        for label in [
            "INTENT:", "CONCEPTS:", "ENTITIES:",
            "COGNITIVE CONFIDENCE:", "COGNITIVE UNCERTAINTY:",
        ]:
            self.assertNotIn(label, prompt)

    def test_evidence_rendered_as_bullets_not_list_repr(self):
        eng = make_engine()
        prompt = eng.build_model_prompt(
            "hello",
            base_trace(evidence=[{"content": "a real fact"}]),
        )
        self.assertIn("- a real fact", prompt)
        self.assertNotIn("['a real fact']", prompt)

    def test_empty_evidence_produces_no_background_section(self):
        eng = make_engine()
        prompt = eng.build_model_prompt("hello", base_trace())
        self.assertNotIn("background", prompt.lower())


class TestConversationalTurnFormat(unittest.TestCase):

    def test_prompt_ends_with_todd_you_turn_structure(self):
        eng = make_engine()
        prompt = eng.build_model_prompt("hi there", base_trace())
        self.assertTrue(prompt.rstrip().endswith("You:"))
        self.assertIn("Todd: hi there", prompt)

    def test_system_instruction_is_natural_not_bureaucratic(self):
        eng = make_engine()
        prompt = eng.build_model_prompt("hi", base_trace())
        self.assertIn("real conversation", prompt)
        self.assertNotIn(
            "Process the user's message using the available "
            "cognitive trace",
            prompt,
        )


if __name__ == "__main__":
    unittest.main()

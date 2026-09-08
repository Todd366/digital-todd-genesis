"""
Regression tests for patch 020 -- core judgment (real lived
lessons from Todd's autobiography, honestly attributed, never
framed as Digital Todd's own felt experience).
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


class TestCoreJudgmentModule(unittest.TestCase):

    def test_all_lessons_have_required_fields(self):
        from core.identity.core_judgment import CORE_LESSONS
        self.assertGreaterEqual(len(CORE_LESSONS), 3)
        for entry in CORE_LESSONS:
            self.assertIn("lesson", entry)
            self.assertIn("context", entry)
            self.assertTrue(entry["lesson"].strip())
            self.assertTrue(entry["context"].strip())

    def test_get_lesson_returns_valid_entry(self):
        from core.identity.core_judgment import (
            get_lesson, CORE_LESSONS
        )
        picked = get_lesson()
        self.assertIn(picked, CORE_LESSONS)

    def test_get_lesson_with_explicit_index(self):
        from core.identity.core_judgment import get_lesson
        first = get_lesson(0)
        second = get_lesson(0)
        self.assertEqual(first, second)


class TestAdviceHandlerWiring(unittest.TestCase):

    def test_what_have_you_learned_returns_a_real_lesson(self):
        eng = make_engine()
        eng.model_bridge.speaker = MagicMock(
            is_todd=True, name="Todd"
        )
        response = eng.answer("what have you learned")
        self.assertIn("Todd's lived experience", response)

    def test_give_me_advice_returns_a_real_lesson(self):
        eng = make_engine()
        eng.model_bridge.speaker = MagicMock(
            is_todd=True, name="Todd"
        )
        response = eng.answer("give me some advice")
        self.assertIn("Todd's lived experience", response)

    def test_lesson_is_never_framed_as_digital_todds_own_experience(self):
        eng = make_engine()
        eng.model_bridge.speaker = MagicMock(
            is_todd=True, name="Todd"
        )
        response = eng.answer("what have you learned")
        self.assertIn("not something I've lived myself", response)


class TestIdentityIncludesPurposeStatement(unittest.TestCase):

    def test_who_are_you_includes_why_i_exist(self):
        eng = make_engine()
        eng.model_bridge.speaker = MagicMock(
            is_todd=True, name="Todd"
        )
        response = eng.answer("who are you")
        self.assertIn(
            "preserve why decisions were made", response
        )


if __name__ == "__main__":
    unittest.main()

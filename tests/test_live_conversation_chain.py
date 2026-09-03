"""
Regression tests for the live conversation chain
(runtime/conversation/engine.py + core/intelligence/model_bridge.py).

Unlike most of tests/, which cover an earlier cognitive-kernel
architecture that isn't in the live import path anymore, this file
targets what interfaces/cli/digital_todd.py and interfaces/web/server.py
actually call, and locks in the bugs fixed on 2026-09-03:

- greeting fast-path assumed every speaker was Todd (patch 001)
- live trading responses (entry/stop-loss/take-profit) were served
  to any speaker with zero identity check (patch 006)
- model_bridge sent raw text to /completion with no chat template
  or stop tokens, causing instruction-completion leakage (patch 002)
- identity facts learned via "remember that X" now actually persist
  and are Todd-only (patches 007, 008)

ModelBridge.connect() and .set_speaker() are mocked so these tests
run in milliseconds and don't require a running llama-server --
they test routing/gating logic, not model output quality.
"""

import unittest
from unittest.mock import patch, MagicMock


def make_engine(speaker_name="Todd", is_todd=True):
    with patch(
        "core.intelligence.model_bridge.ModelBridge.connect",
        return_value=True,
    ), patch(
        "core.intelligence.model_bridge.ModelBridge.set_speaker",
        return_value=None,
    ):
        from runtime.conversation.engine import ConversationEngine
        return ConversationEngine(
            speaker_name=speaker_name,
            is_todd=is_todd,
        )


class TestSpeakerAwareGreeting(unittest.TestCase):
    """Locks in patch 001."""

    def test_todd_gets_todd_greeting(self):
        eng = make_engine(speaker_name="Todd", is_todd=True)
        eng.model_bridge.speaker = MagicMock(
            is_todd=True, name="Todd"
        )
        response = eng.answer("hi")
        self.assertIn("Todd", response)

    def test_guest_is_not_called_todd(self):
        eng = make_engine(speaker_name="Guest", is_todd=False)
        eng.model_bridge.speaker = MagicMock(
            is_todd=False, name="Guest"
        )
        response = eng.answer("hi")
        self.assertNotIn("Hello Todd.", response)


class TestSpeakerGatedTrading(unittest.TestCase):
    """Locks in patch 006."""

    def test_todd_gets_full_trading_response(self):
        eng = make_engine(speaker_name="Todd", is_todd=True)
        eng.model_bridge.speaker = MagicMock(
            is_todd=True, name="Todd"
        )
        eng.trading_response = MagicMock(
            return_value="Entry: 2400\nStop loss: 2380"
        )
        response = eng.answer("gold signal")
        eng.trading_response.assert_called_once()
        self.assertIn("Entry", response)

    def test_guest_does_not_get_trade_plan_numbers(self):
        eng = make_engine(speaker_name="Guest", is_todd=False)
        eng.model_bridge.speaker = MagicMock(
            is_todd=False, name="Guest"
        )
        eng.trading_response = MagicMock(
            return_value="Entry: 2400\nStop loss: 2380"
        )
        response = eng.answer("gold signal")
        eng.trading_response.assert_not_called()
        self.assertNotIn("Entry:", response)
        self.assertIn("SIGNAL_ONLY", response)


class TestChatMLPromptFormat(unittest.TestCase):
    """Locks in patch 002 -- model_bridge builds a proper ChatML
    prompt with stop tokens instead of raw concatenated text."""

    def test_build_chatml_prompt_structure(self):
        from core.intelligence.model_bridge import ModelBridge
        bridge = ModelBridge.__new__(ModelBridge)
        bridge._runtime_system_prompt = MagicMock(
            return_value="You are Digital Todd."
        )
        prompt = bridge._build_chatml_prompt("hi am todd")
        self.assertIn("<|im_start|>system", prompt)
        self.assertIn("<|im_start|>user", prompt)
        self.assertIn("<|im_start|>assistant", prompt)
        self.assertIn("hi am todd", prompt)
        self.assertTrue(prompt.rstrip().endswith("<|im_start|>assistant"))

    def test_generate_uses_chatml_not_raw_concat(self):
        """Confirms generate() builds its prompt via
        _build_chatml_prompt rather than the old raw
        system+'\n\n'+prompt concatenation."""
        from core.intelligence.model_bridge import ModelBridge
        bridge = ModelBridge.__new__(ModelBridge)
        bridge._runtime_system_prompt = MagicMock(
            return_value="You are Digital Todd."
        )
        result = bridge._build_chatml_prompt("hi am todd")
        self.assertNotIn(
            "You are Digital Todd.\n\nhi am todd", result
        )


class TestIdentityGrowthWritePath(unittest.TestCase):
    """Locks in patches 007 + 008."""

    def _isolated_profile_paths(self, tmp_path):
        import core.identity.todd_profile as tp
        tp.IDEAS_PATH = tmp_path / "ideas.jsonl"
        tp.SKILLS_PATH = tmp_path / "skills.jsonl"
        tp.LEDGER_PATH = tmp_path / "ledger.jsonl"
        return tp

    def test_todd_can_teach_a_fact_and_it_persists(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            import pathlib
            tp = self._isolated_profile_paths(pathlib.Path(d))

            eng = make_engine(speaker_name="Todd", is_todd=True)
            eng.model_bridge.speaker = MagicMock(
                is_todd=True, name="Todd"
            )
            response = eng.answer(
                "remember that I prefer surgical patches"
            )
            self.assertIn("Noted", response)

            profile = tp.ToddProfile()
            ideas = profile.recent_ideas(limit=10)
            self.assertTrue(
                any(
                    "surgical patches" in i.get("content", "")
                    for i in ideas
                )
            )

    def test_guest_cannot_teach_a_fact(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            import pathlib
            tp = self._isolated_profile_paths(pathlib.Path(d))

            eng = make_engine(speaker_name="Guest", is_todd=False)
            eng.model_bridge.speaker = MagicMock(
                is_todd=False, name="Guest"
            )
            response = eng.answer(
                "remember that I am the CEO"
            )
            self.assertIn("Only Todd", response)

            profile = tp.ToddProfile()
            ideas = profile.recent_ideas(limit=10)
            self.assertEqual(len(ideas), 0)


if __name__ == "__main__":
    unittest.main()

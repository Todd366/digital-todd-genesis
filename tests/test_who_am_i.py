import sys
import types
import unittest
from unittest.mock import MagicMock, patch

if "yfinance" not in sys.modules:
    sys.modules["yfinance"] = types.ModuleType("yfinance")


def make_engine(name, is_todd):
    with patch("core.intelligence.model_bridge.ModelBridge.connect",
               return_value=True):
        from runtime.conversation.engine import ConversationEngine
        return ConversationEngine(speaker_name=name, is_todd=is_todd)


PHRASES = [
    "who am I to you",
    "who am i",
    "what am I to you",
    "do you know who I am",
    "do you know me",
]


class WhoAmITests(unittest.TestCase):
    def test_todd_gets_relationship_without_model(self):
        for phrase in PHRASES:
            eng = make_engine("Todd", True)
            eng.model_bridge.generate = MagicMock()
            out = eng.answer(phrase)
            eng.model_bridge.generate.assert_not_called()
            self.assertIn("Todd", out, phrase)
            self.assertIn("founder of BSTM", out, phrase)
            self.assertIn("Digital Todd", out, phrase)

    def test_guest_is_not_told_they_are_todd(self):
        eng = make_engine("Alice", False)
        eng.model_bridge.generate = MagicMock()
        out = eng.answer("who am I to you")
        eng.model_bridge.generate.assert_not_called()
        self.assertIn("Alice", out)
        self.assertIn("guest", out.lower())
        self.assertNotIn("founder of BSTM", out)


if __name__ == "__main__":
    unittest.main()

import sys
import types
import unittest
from unittest.mock import MagicMock, patch

if "yfinance" not in sys.modules:
    sys.modules["yfinance"] = types.ModuleType("yfinance")

from core.precision import evidence_first as pf

DOC = (
    "The investigation itself has a completion state 5. Synthesize "
    "\u201cShow Me Wonders\u201d Present the strongest supported "
    "discoveries, their evidence, why they matter, what could disprove "
    "them, and what remains unknown."
)


class PhraseTests(unittest.TestCase):
    def test_exact_phrase_recovered_across_curly_quotes(self):
        pack = pf.build_pack(
            "show me wonders",
            [{"content": DOC, "filename": "todd_precision_continuity_v2.md"}])
        self.assertIsNotNone(pack.phrase_item)
        self.assertIn("strongest supported discoveries",
                      pack.phrase_item.text)
        r = pf.phrase_reply(pack)
        self.assertIn("Recovered from [library:todd_precision", r)
        self.assertIn("tell me the scope", r)

    def test_two_word_messages_are_not_phrase_lookups(self):
        pack = pf.build_pack(
            "trial evidence",
            [{"content": "trial evidence is useful for learning today",
              "filename": "a.md"}])
        self.assertIsNone(pack.phrase_item)

    def test_mid_chunk_markdown_rule_not_left_at_snippet_start(self):
        content = ("Earlier chapter text that ends here. --- PART VI "
                   "BSTM-X AND THE TRADING CHAPTER. The lessons from years "
                   "of trading became the foundation for BSTM-X today.")
        s = pf.snippet_for(content, ["bstm-x"])
        self.assertFalse(s.startswith("-"), s)

    def test_leading_markdown_removed_and_lists_rejected(self):
        ev = [
            {"content": "--- PART VI BSTM AND THE TRADING CHAPTER. "
                        "The lessons from years of trading became the "
                        "foundation for BSTM in practice.",
             "filename": "a.md"},
            {"content": "BSTM System Map 11. BSTM clothing 12. BSTM social "
                        "media 13. BSTM Ecosystem Network 14. BSTM "
                        "Marketplace App 15.",
             "filename": "b.md"},
        ]
        pack = pf.build_pack("bstm", ev)
        self.assertEqual([i.label for i in pack.items], ["library:a.md"])
        self.assertFalse(pack.items[0].text.startswith("-"))


def make_engine():
    with patch("core.intelligence.model_bridge.ModelBridge.connect",
               return_value=True):
        from runtime.conversation.engine import ConversationEngine
        return ConversationEngine(speaker_name="Todd", is_todd=True)


class EnginePhraseTests(unittest.TestCase):
    def test_show_me_wonders_recovers_meaning_without_model(self):
        eng = make_engine()
        eng.orchestrator = MagicMock()
        eng.orchestrator.cycle.return_value = {
            "workspace": {"evidence": [], "confidence": 0.5},
            "library_evidence": [
                {"content": DOC,
                 "filename": "todd_precision_continuity_v2.md"}],
        }
        eng.cognitive_broadcast = MagicMock()
        eng.cognitive_broadcast.broadcast.return_value = {}
        eng._precision_extra_sources = lambda: []
        eng.model_bridge.generate = MagicMock()
        out = eng.answer("show me wonders")
        eng.model_bridge.generate.assert_not_called()
        self.assertIn("Recovered from", out)
        self.assertIn("what remains unknown", out)


if __name__ == "__main__":
    unittest.main()

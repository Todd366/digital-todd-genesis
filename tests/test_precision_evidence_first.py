import sys
import types
import unittest
from unittest.mock import MagicMock, patch

if "yfinance" not in sys.modules:
    sys.modules["yfinance"] = types.ModuleType("yfinance")

from core.precision import evidence_first as pf

BSTMX = (
    "BSTM-X is BSTM's trading technology ecosystem (Department 02). "
    "It has a trading platform, a trading engine and bot, and a market "
    "analysis pipeline built by BSTM."
)
IRRELEVANT = (
    "APIs were tested. Interfaces were built. Applications were "
    "deployed. Tests were run. Failures were investigated."
)


class TermTests(unittest.TestCase):
    def test_show_me_wonders(self):
        self.assertEqual(pf.key_terms("show me wonders"), ["wonders"])

    def test_bstmx_kept_whole(self):
        self.assertEqual(pf.key_terms("what is BSTM-X"), ["bstm-x"])

    def test_preference_and_prefer_share_a_stem_for_recall(self):
        pack = pf.build_pack(
            "what do you remember about my preferences?",
            [],
            [{
                "source": "profile",
                "label": "profile:idea",
                "content": "I prefer short answers",
            }],
        )
        self.assertEqual(pf.stem("preferences"), "prefer")
        self.assertEqual(pf.stem("prefer"), "prefer")
        self.assertEqual(len(pack.items), 1)
        self.assertIn("preferences", pack.items[0].matched)
        self.assertIn("short answers", pack.items[0].text)

    def test_chitchat_has_no_terms(self):
        self.assertEqual(pf.key_terms("how are you today"), [])

    def test_instruction_words_do_not_dilute_subject_terms(self):
        self.assertEqual(
            pf.key_terms("compare BSTM and ELOS briefly in a short list"),
            ["bstm", "elos"],
        )

    def test_bare_followup_expands_from_previous_question(self):
        expanded = pf.expand_followup(
            "and the second one?",
            previous_user="explain BSTM-X trading departments",
        )
        self.assertIn("bstm-x", expanded)
        self.assertIn("trading", expanded)


class PackTests(unittest.TestCase):
    def test_exact_multi_term_result_is_ranked_ahead_of_partial_result(self):
        ev = [
            {"content": "BSTM-X has market automation and a trading platform.",
             "filename": "partial.md"},
            {"content": "BSTM-X and ELOS together form the ecosystem architecture.",
             "filename": "exact.md"},
        ]
        pack = pf.build_pack("BSTM-X ELOS", ev)
        self.assertTrue(pack.items)
        self.assertEqual(pack.items[0].label, "library:exact.md")
    def test_irrelevant_chunk_is_dropped(self):
        ev = [{"content": IRRELEVANT, "filename": "x.md"}]
        pack = pf.build_pack("what is BSTM-X", ev)
        self.assertEqual(pack.items, [])
        self.assertEqual(pack.unmatched, ["bstm-x"])

    def test_relevant_chunk_kept_with_label_and_excerpt(self):
        ev = [{"content": IRRELEVANT, "filename": "x.md"},
              {"content": BSTMX, "filename": "bstmx.md"}]
        pack = pf.build_pack("what is BSTM-X", ev)
        self.assertEqual(len(pack.items), 1)
        self.assertEqual(pack.items[0].label, "library:bstmx.md")
        self.assertIn("trading technology ecosystem", pack.items[0].text)
        self.assertEqual(pack.unmatched, [])

    def test_current_message_is_not_evidence_for_itself(self):
        extra = [{"source": "session", "label": "this session",
                  "content": "show me wonders"}]
        pack = pf.build_pack("show me wonders", [], extra)
        self.assertEqual(pack.items, [])

    def test_earlier_definition_counts(self):
        extra = [{"source": "session", "label": "this session",
                  "content": "wonders means the strongest verified discoveries"}]
        pack = pf.build_pack("show me wonders", [], extra)
        self.assertEqual(len(pack.items), 1)

    def test_diagram_characters_removed_and_heading_dropped(self):
        ev = [
            {"content": "6.2 Speed of Life Conversion 16 evidence",
             "filename": "h.md"},
            {"content": "EVIDENCE \u2502 \u25bc COMPARISON \u250c\u2500\u2500\u2510 CONFIRM "
                        "ERROR \u2514\u2500\u2500\u2518 then learning updates the model "
                        "from what the evidence showed in practice",
             "filename": "d.md"},
        ]
        pack = pf.build_pack("evidence", ev)
        self.assertEqual([i.label for i in pack.items], ["library:d.md"])
        self.assertNotIn("\u2502", pack.items[0].text)

    def test_snippet_does_not_cut_mid_word(self):
        long = ("Alpha beta. " * 60) + "Target sentence here. " + ("Omega. " * 60)
        s = pf.snippet_for(long, ["target"])
        self.assertTrue(s.startswith("Target"))
        self.assertTrue(s.endswith((".", "...")))


class ReplyTests(unittest.TestCase):
    def test_unknown_reply_names_terms_and_sources(self):
        pack = pf.build_pack("show me wonders", [])
        r = pf.unknown_reply(pack, ["knowledge library", "this session"])
        self.assertIn("wonders", r)
        self.assertIn("knowledge library", r)
        self.assertIn("model:", r)

    def test_extractive_reply_has_labels_and_gaps(self):
        pack = pf.build_pack(
            "what is bstm-x and zorblax",
            [{"content": BSTMX, "filename": "bstmx.md"}])
        r = pf.extractive_reply(pack, note="model unavailable")
        self.assertIn("[library:bstmx.md]", r)
        self.assertIn("zorblax", r)
        self.assertIn("model unavailable", r)

    def test_grounding(self):
        pack = pf.build_pack(
            "what is bstm-x", [{"content": BSTMX, "filename": "b.md"}])
        good = "BSTM-X is the trading technology ecosystem with a platform and engine."
        bad = "It was designed as a surgical patch and launched in October by volunteers."
        self.assertTrue(pf.is_grounded(good, pack, "what is bstm-x"))
        self.assertFalse(pf.is_grounded(bad, pack, "what is bstm-x"))


def make_engine():
    with patch("core.intelligence.model_bridge.ModelBridge.connect",
               return_value=True), patch(
            "core.intelligence.model_bridge.ModelBridge.set_speaker",
            return_value=None):
        from runtime.conversation.engine import ConversationEngine
        return ConversationEngine(speaker_name="Todd", is_todd=True)


def stub_cognition(eng, library=None):
    eng.orchestrator = MagicMock()
    eng.orchestrator.cycle.return_value = {
        "workspace": {"evidence": [], "confidence": 0.5},
        "library_evidence": library or [],
    }
    eng.cognitive_broadcast = MagicMock()
    eng.cognitive_broadcast.broadcast.return_value = {}
    eng.build_model_prompt = MagicMock(return_value="PROMPT")


class EnginePrecisionTests(unittest.TestCase):
    def test_unknown_term_never_reaches_model(self):
        eng = make_engine()
        stub_cognition(eng)
        eng._precision_extra_sources = lambda: []
        eng.model_bridge = MagicMock()
        out = eng.cognitive_response("show me wonders")
        eng.model_bridge.generate.assert_not_called()
        self.assertIn("nothing recorded", out)
        self.assertIn("wonders", out)

    def test_model_failure_is_not_shown_as_an_answer(self):
        eng = make_engine()
        stub_cognition(eng)
        eng._precision_extra_sources = lambda: []
        eng.model_bridge = MagicMock()
        eng.model_bridge.generate.return_value = {
            "response": "Local model inference timed out after 240s",
            "success": False}
        out = eng.cognitive_response("how are you today")
        self.assertNotIn("inference timed out after 240s (", out)
        self.assertIn("did not answer", out)

    def test_model_failure_with_evidence_answers_from_sources(self):
        eng = make_engine()
        stub_cognition(eng, library=[{"content": BSTMX,
                                      "filename": "bstmx.md"}])
        eng._precision_extra_sources = lambda: []
        eng.model_bridge = MagicMock()
        eng.model_bridge.generate.return_value = {
            "response": "timed out", "success": False}
        out = eng.cognitive_response("what is bstm-x")
        self.assertIn("From my sources", out)
        self.assertIn("library:bstmx.md", out)

    def test_ungrounded_model_answer_is_replaced(self):
        eng = make_engine()
        stub_cognition(eng, library=[{"content": BSTMX,
                                      "filename": "bstmx.md"}])
        eng._precision_extra_sources = lambda: []
        eng.model_bridge = MagicMock()
        eng.model_bridge.generate.return_value = {
            "response": "It was designed as a surgical patch launched in "
                        "October by volunteers.", "success": True}
        out = eng.cognitive_response("what is bstm-x")
        self.assertIn("From my sources", out)
        self.assertNotIn("surgical", out)

    def test_grounded_model_answer_kept_with_sources_line(self):
        eng = make_engine()
        stub_cognition(eng, library=[{"content": BSTMX,
                                      "filename": "bstmx.md"}])
        eng._precision_extra_sources = lambda: []
        eng.model_bridge = MagicMock()
        eng.model_bridge.generate.return_value = {
            "response": "BSTM-X is the trading technology ecosystem with "
                        "a platform and engine.", "success": True}
        out = eng.cognitive_response("what is bstm-x")
        self.assertIn("trading technology ecosystem", out)
        self.assertIn("Sources: library:bstmx.md", out)

    def test_model_prefix_bypasses_gate_and_is_labelled(self):
        eng = make_engine()
        stub_cognition(eng)
        eng._precision_extra_sources = lambda: []
        eng.model_bridge = MagicMock()
        eng.model_bridge.generate.return_value = {
            "response": "Photosynthesis turns light into sugar.",
            "success": True}
        out = eng.answer("model: explain photosynthesis")
        self.assertIn("unverified", out)
        self.assertIn("Photosynthesis", out)


if __name__ == "__main__":
    unittest.main()

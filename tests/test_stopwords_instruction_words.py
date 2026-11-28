import sys
import types
import unittest

if "yfinance" not in sys.modules:
    sys.modules["yfinance"] = types.ModuleType("yfinance")

from core.precision import evidence_first as ef

INSTRUCTION_WORDS = [
    "summarise", "summarize", "sentence", "difference", "between",
    "decide", "explain", "describe",
]


class InstructionWordTests(unittest.TestCase):
    def test_instruction_words_are_stopwords(self):
        for w in INSTRUCTION_WORDS:
            self.assertIn(w, ef.STOPWORDS, w)

    def test_key_terms_drop_instruction_words(self):
        terms = ef.key_terms(
            "summarise in one sentence the difference between "
            "ledgers and journals, then decide and explain")
        for w in INSTRUCTION_WORDS:
            self.assertNotIn(w, terms, w)
        self.assertIn("ledgers", terms)
        self.assertIn("journals", terms)

    def test_extractive_reply_never_lists_instruction_words_as_missing(self):
        evidence = [{
            "source": "library", "filename": "doc.md",
            "content": "The journals record every decision with a "
                       "timestamp so that history stays auditable later.",
        }]
        pack = ef.build_pack(
            "summarise in one sentence the difference between "
            "journals and ledgers", evidence)
        reply = ef.extractive_reply(pack)
        low = reply.lower()
        self.assertIn("not found in my sources: ledgers", low)
        for w in ("summarise", "sentence", "difference", "between"):
            self.assertNotIn(w, low.split("not found in my sources:")[1])

    def test_filler_one_is_not_a_term(self):
        self.assertNotIn("one", ef.key_terms("explain in one sentence"))

    def test_pure_instruction_message_has_no_terms(self):
        self.assertEqual(
            ef.key_terms("please summarize and explain, then decide"), [])


if __name__ == "__main__":
    unittest.main()

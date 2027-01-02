"""Patch 059 (B46): short facts Todd asked to be remembered can be recalled."""
import sys
import types
import unittest

if "yfinance" not in sys.modules:
    sys.modules["yfinance"] = types.ModuleType("yfinance")

from core.precision import evidence_first as ef


def src(source, content):
    return {"source": source, "label": source + ":x", "content": content}


class ShortFactTests(unittest.TestCase):
    def test_short_profile_fact_is_found(self):
        p = ef.build_pack("what is my favourite colour?", [],
                          [src("profile", "my favourite colour is teal")])
        self.assertEqual(len(p.items), 1)
        self.assertEqual(p.unmatched, [])
        self.assertIn("teal", p.items[0].text)

    def test_short_journal_fact_is_found(self):
        p = ef.build_pack("what is my project called", [],
                          [src("journal", "my project is called Sunrise")])
        self.assertEqual(len(p.items), 1)

    def test_short_library_heading_is_still_filtered(self):
        p = ef.build_pack("what is the colour", [src("library", "colour teal")], [])
        self.assertEqual(p.items, [])

    def test_one_word_profile_fragment_is_still_filtered(self):
        p = ef.build_pack("what is teal", [], [src("profile", "teal")])
        self.assertEqual(p.items, [])

    def test_own_statements_are_labelled_as_such(self):
        p = ef.build_pack("what is my favourite colour?", [],
                          [src("profile", "my favourite colour is teal")])
        out = ef.extractive_reply(p)
        self.assertTrue(out.startswith("You told me:"))
        self.assertNotIn("From my sources", out)
        lib = ef.build_pack("explain the wait rule engine", [src("library",
                            "The wait rule engine holds back a signal when agreement between timeframes is low.")], [])
        self.assertTrue(ef.extractive_reply(lib).startswith("From my sources:"))


if __name__ == "__main__":
    unittest.main()


class EngineMemoryTopicTests(unittest.TestCase):
    def _engine(self, is_todd=True):
        from runtime.conversation.engine import ConversationEngine
        return ConversationEngine(speaker_name="Todd" if is_todd else "Sam", is_todd=is_todd)

    def test_unrelated_past_questions_are_not_listed_as_topics(self):
        e = self._engine()
        fake = [types.SimpleNamespace(subject="are you Todd?"),
                types.SimpleNamespace(subject="what did Todd tell you to remember?")]
        e.search_states = lambda m: []
        e.search_memory = lambda m: fake
        out = e.answer("what do you know about zxqv plumbing")
        self.assertNotIn("Topics we've actually discussed", out)

    def test_related_topics_are_still_listed(self):
        e = self._engine()
        fake = [types.SimpleNamespace(subject="plumbing basics"),
                types.SimpleNamespace(subject="are you Todd?")]
        e.search_states = lambda m: []
        e.search_memory = lambda m: fake
        out = e.answer("what do you know about plumbing")
        self.assertIn("plumbing basics", out)
        self.assertNotIn("are you Todd", out)

    def test_guest_asking_who_it_is_speaking_with(self):
        e = self._engine(is_todd=False)
        out = e.answer("who are you speaking with?")
        self.assertNotIn("local-first, deterministic personal AI", out)
        self.assertIn("guest", out.lower())
        self.assertIn("do not treat you as todd", out.lower())

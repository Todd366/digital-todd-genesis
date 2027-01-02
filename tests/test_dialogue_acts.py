import os
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

if "yfinance" not in sys.modules:
    sys.modules["yfinance"] = types.ModuleType("yfinance")

from core.conversation import dialogue_acts as da
from core.conversation.preferences import ConversationPrefs
from core.conversation.thread_memory import ThreadMemory
from core.conversation.recall_skills import answer_recall
from core.precision import evidence_first as ef


class ClassifyTests(unittest.TestCase):
    def test_acts_recognised(self):
        table = {
            "yohhh buddy sup long time no talk, what have you been up to currently ?": "status",
            "hi Digital todd": "greeting",
            "hiya": "greeting",
            "good morning Todd": "greeting",
            "how are you": "status",
            "hello there digital todd how are you doing today": "status",
            "today please behave different": "behave_different",
            "please stop refering to my source its even unneccesary": "pref_hide_sources",
            "stop showing sources": "pref_hide_sources",
            "show sources again": "pref_show_sources",
            "thats not precise buddy and your conversation skills are poor": "feedback_negative",
            "you are wrong": "feedback_negative",
            "you keep forgetting what you said": "feedback_forgetting",
            "thanks": "thanks",
            "ok": "ack",
        }
        for msg, act in table.items():
            self.assertEqual(da.classify(msg), act, msg)

    def test_ordinary_messages_are_not_intercepted(self):
        for msg in [
            "hey what is the gold price",
            "what is poor performance in trading",
            "what did the engine say about gold",
            "explain why this is wrong",
            "I forgot my password what should I do",
            "show me the sources of that claim",
            "remember that I like tea",
            "ey buddy whats the time right now and what do u think about us",
            "give me a signal on gold",
            "x" * 200,
        ]:
            self.assertIsNone(da.classify(msg), msg)


class ReplyTests(unittest.TestCase):
    def ctx(self, **kw):
        base = {"name": "Todd", "is_todd": True, "message": "hi", "thread": None,
                "journal_stats": None, "last_assistant": ""}
        base.update(kw)
        return base

    def test_hide_sources_sets_pref_and_journals_for_todd_only(self):
        _, eff = da.build_reply("pref_hide_sources", self.ctx())
        self.assertEqual(eff["pref"], ("show_sources", False))
        self.assertEqual(eff["journal"][0], "preference")
        _, eff = da.build_reply("pref_hide_sources", self.ctx(is_todd=False, name="Guest"))
        self.assertEqual(eff["pref"], ("show_sources", False))
        self.assertNotIn("journal", eff)

    def test_status_is_honest_and_uses_real_stats(self):
        text, _ = da.build_reply("status", self.ctx(
            journal_stats={"entries": 21, "sessions": 14}))
        self.assertIn("No background cycle runs between sessions", text)
        self.assertIn("work queue persist", text)
        self.assertIn("14 sessions and 21 journal entries", text)

    def test_guest_greeting_leaks_nothing_private(self):
        with tempfile.TemporaryDirectory() as d:
            t = ThreadMemory(session_id="20260101_000000_1", directory=d)
            t.add("secret todd topic", "secret answer", is_todd=True)
            cur = ThreadMemory(session_id="20260102_000000_2", directory=d)
            text, _ = da.build_reply("status", self.ctx(
                is_todd=False, name="Guest", thread=cur,
                journal_stats={"entries": 5, "sessions": 2}))
            self.assertNotIn("secret", text)
            self.assertNotIn("journal", text)

    def test_todd_greeting_mentions_last_session_topic(self):
        with tempfile.TemporaryDirectory() as d:
            ThreadMemory(session_id="20260101_000000_1", directory=d).add(
                "the wait rule question", "answer", is_todd=True)
            cur = ThreadMemory(session_id="20260102_000000_2", directory=d)
            text, _ = da.build_reply("greeting", self.ctx(thread=cur))
            self.assertIn("the wait rule question", text)

    def test_feedback_reply_does_not_overclaim(self):
        text, eff = da.build_reply("feedback_negative", self.ctx(
            last_assistant="From my sources:\n- x"))
        self.assertIn("dumped sources", text)
        self.assertIn("not built yet", text)
        self.assertEqual(eff["journal"][0], "correction")


class PrefsTests(unittest.TestCase):
    def test_persist_and_session_only(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "p.json")
            a = ConversationPrefs(path=path, persist=True)
            self.assertTrue(a.get("show_sources"))
            a.set("show_sources", False)
            self.assertFalse(ConversationPrefs(path=path).get("show_sources"))
            g = ConversationPrefs(path=os.path.join(d, "g.json"), persist=False)
            g.set("show_sources", False)
            self.assertFalse(os.path.exists(os.path.join(d, "g.json")))
            with self.assertRaises(KeyError):
                a.set("nope", 1)


class PlainReplyTests(unittest.TestCase):
    def test_plain_reply_has_no_source_scaffolding(self):
        item = ef.Item(source="library", label="doc.md",
                       text="The wait rule needs agreement.", matched=["wait"], score=1.0)
        pack = ef.Pack(terms=["wait", "rule"], items=[item], unmatched=[])
        self.assertEqual(ef.plain_reply(pack), "The wait rule needs agreement.")
        low = ef.Pack(terms=["a1", "b2", "c3"], items=[item], unmatched=["b2", "c3"])
        self.assertIn("don't have a solid answer", ef.plain_reply(low))
        self.assertNotIn("From my sources", ef.plain_reply(low))
        self.assertIn("don't have a solid answer", ef.plain_reply(ef.Pack()))


class PrivacyAndNumberingTests(unittest.TestCase):
    def test_previous_session_excludes_guest_rows_and_guest_cannot_recall(self):
        with tempfile.TemporaryDirectory() as d:
            ThreadMemory(session_id="20260101_000000_1", directory=d).add(
                "guest talk", "guest reply", is_todd=False)
            cur = ThreadMemory(session_id="20260102_000000_2", directory=d)
            rows, name = cur.previous_session_turns()
            self.assertEqual(rows, [])
            cur.add("q", "a")
            out = answer_recall("what did we talk about last time", cur,
                                allow_previous=False)
            self.assertIn("only share earlier sessions with Todd", out)

    def test_recap_numbering_is_sequential(self):
        with tempfile.TemporaryDirectory() as d:
            t = ThreadMemory(session_id="n", directory=d)
            t.add("one", "a")
            t.add("what did you say", "x", route="recall")
            t.add("two", "b")
            out = answer_recall("what were we talking about", t)
            self.assertIn("1. You: one", out)
            self.assertIn("2. You: two", out)


class EngineActTests(unittest.TestCase):
    def _engine(self, is_todd=True):
        from runtime.conversation.engine import ConversationEngine
        e = ConversationEngine(speaker_name="Todd" if is_todd else "Guest", is_todd=is_todd)
        d = tempfile.mkdtemp()
        e._thread_mem = ThreadMemory(session_id="eng", directory=d, persist=False)
        e._prefs_obj = ConversationPrefs(path=os.path.join(d, "prefs.json"), persist=is_todd)
        return e

    def test_greeting_never_reaches_the_model(self):
        e = self._engine()
        with patch.object(type(e.model_bridge), "generate",
                          side_effect=AssertionError("model must not run")):
            out = e.answer("yohhh buddy sup long time no talk, what have you been up to currently ?")
        self.assertIn("Todd", out)
        self.assertNotIn("From my sources", out)
        self.assertEqual(e._thread().turns[-1]["route"], "act:status")

    def test_hide_sources_preference_applies_and_is_journaled(self):
        e = self._engine()
        calls = []

        class FakeJournal:
            def record(self, kind, text, source="todd"):
                calls.append((kind, text))
                return {}

            def stats(self):
                return {"entries": 3, "sessions": 1}

        with patch("core.identity.identity_journal.IdentityJournal", FakeJournal):
            out = e.answer("please stop refering to my source its even unneccesary")
        self.assertIn("stop listing sources", out)
        self.assertFalse(e._show_sources())
        self.assertEqual(calls[0][0], "preference")
        with patch("core.identity.identity_journal.IdentityJournal", FakeJournal):
            e.answer("show sources again")
        self.assertTrue(e._show_sources())

    def test_guest_preference_is_session_only_and_not_journaled(self):
        e = self._engine(is_todd=False)

        class Boom:
            def record(self, *a, **k):
                raise AssertionError("guest must not write the journal")

            def stats(self):
                return {}

        with patch("core.identity.identity_journal.IdentityJournal", Boom):
            e.answer("stop showing sources")
        self.assertFalse(e._show_sources())

    def test_factual_question_is_not_intercepted(self):
        e = self._engine()
        self.assertIsNone(e._dialogue_act("hey what is the gold price"))


if __name__ == "__main__":
    unittest.main()

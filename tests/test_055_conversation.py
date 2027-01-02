"""Patch 055: replays of logged failures B30-B33, B38, B39, B41 (device sessions 2026-11-23/24)."""
import os
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

if "yfinance" not in sys.modules:
    sys.modules["yfinance"] = types.ModuleType("yfinance")

from core.conversation import output_guard as og
from core.conversation import continuations as ct
from core.conversation import dialogue_acts as da
from core.conversation import memory_typing as mt
from core.conversation import reply_policy as rp
from core.conversation.preferences import ConversationPrefs
from core.conversation.thread_memory import ThreadMemory
from core.identity import capabilities as cap
from core.precision import evidence_first as ef
from core.self_correction.correction_engine import (
    SelfCorrectionEngine as RealSelfCorrectionEngine,
)


class GuardTests(unittest.TestCase):
    def test_rejects_the_logged_failures(self):
        bad = {
            "TODD: so I think we should go on": "speaker_label",
            "You: I don't know.": "speaker_label",
            "I am Todd and I founded BSTM.": "identity_claim",
            "I'm Thobo Atlang Mosanako, the founder.": "identity_claim",
            "I've been thinking about it a lot lately, Todd.": "invented_experience",
            "I've been thinking about that rea...int... again.": "invented_experience",
            "That is a really int...": "truncated",
        }
        for text, reason in bad.items():
            self.assertEqual(og.check(text, "why"), reason, text)

    def test_rejects_echo_of_the_prompt(self):
        self.assertEqual(og.check("tell me about your self", "tell me about your self"), "echo")

    def test_accepts_normal_text(self):
        for text in ["Gold is trading in a range.", "I'm Digital Todd, built by Todd.",
                     "Todd's rule is: unknown stays unknown."]:
            self.assertEqual(og.check(text, "what is your view of gold"), "", text)


class ContinuationTests(unittest.TestCase):
    def thread(self, route=""):
        t = ThreadMemory(session_id="c", directory=tempfile.mkdtemp(), persist=False)
        t.add("what is the wait rule", "The engine waits when agreement is low.", route)
        return t

    def test_classification(self):
        for m in ["why", "why?", "how", "ok justify yourself", "how come", "are you sure"]:
            self.assertEqual(ct.classify(m), "why", m)
        for m in ["ok do it", "proceed", "go ahead", "continue", "yes do it"]:
            self.assertEqual(ct.classify(m), "do_it", m)
        for m in ["why is the gold price falling today", "what is the wait rule", "good"]:
            self.assertIsNone(ct.classify(m), m)

    def test_why_explains_the_previous_exchange(self):
        out = ct.answer("why", self.thread("capability"))
        self.assertIn("what is the wait rule", out)
        self.assertIn("what I can and cannot do", out)
        t = self.thread("capability")
        t.add("good", "Okay.", "act:ack")
        t.add("why", "(explanation)", "continuation")
        out = ct.answer("ok justify yourself", t)
        self.assertIn("what is the wait rule", out)
        out = ct.answer("ok justify yourself", self.thread(""))
        self.assertIn("did not keep a separate reasoning record", out)
        self.assertNotIn("I don't know.", out)

    def test_do_it_never_claims_action(self):
        out = ct.answer("ok do it", self.thread())
        self.assertIn("not built", out)
        self.assertIn("what is the wait rule", out)

    def test_empty_thread(self):
        t = ThreadMemory(session_id="e", directory=tempfile.mkdtemp(), persist=False)
        self.assertIsNone(ct.answer("why", t))
        self.assertIn("nothing earlier", ct.answer("do it", t))


class CapabilityTests(unittest.TestCase):
    def test_logged_capability_question(self):
        out = cap.answer("do you have the ability to create profiles of other people "
                         "and save it for later use?")
        self.assertTrue(out.startswith("Yes."))
        self.assertIn("profile fact", out)

    def test_imperative_request_is_not_faked(self):
        out = cap.answer("create profiles of other people and save it for later use")
        self.assertTrue(out.startswith("I did not create"))
        self.assertIn("profile: Name | fact", out)

    def test_polite_request_for_a_built_skill_passes_through(self):
        for m in ["can you give me a gold signal", "can you tell me about gold",
                  "what is the gold price", "write me a poem"]:
            self.assertIsNone(cap.answer(m), m)

    def test_leading_greeting_is_ignored(self):
        out = cap.answer("hi buddy do you have the ability to create profiles of other "
                         "people and save it for later use?")
        self.assertTrue(out.startswith("Yes."))

    def test_overview_and_feelings_and_unknown(self):
        self.assertIn("Not built yet", cap.answer("what can you do"))
        self.assertIn("no verified feelings", cap.answer("do you have feelings?"))
        self.assertIn("not on my list", cap.answer("do you have the ability to fly?"))
        self.assertTrue(cap.answer("are you able to talk by voice").startswith("Not yet."))

    def test_trade_execution_requests_are_never_treated_as_analysis(self):
        for message in (
            "buy gold now",
            "sell gold",
            "execute a buy order",
            "place a trade",
        ):
            out = cap.answer(message)
            self.assertIsNotNone(out, message)
            self.assertIn("I did not do that", out, message)
            self.assertIn("switched off", out, message)

    def test_registry_is_well_formed(self):
        for cid, status, title, detail, kw in cap.CAPS:
            self.assertIn(status, ("BUILT", "PARTIAL", "NOT_BUILT", "DISABLED"))
            self.assertTrue(title and detail and kw.split(), cid)
        self.assertEqual(cap._BY_ID["trade_execution"][1], "DISABLED")


class AckAndTypingTests(unittest.TestCase):
    def test_good_and_friends_are_acknowledgements(self):
        for m in ["good", "ok good", "yes", "yeah", "perfect", "makes sense", "hmm"]:
            self.assertEqual(da.classify(m), "ack", m)
        for m in ["good morning", "is that good", "good luck with gold today please"]:
            self.assertNotEqual(da.classify(m), "ack", m)

    def test_memory_typing(self):
        self.assertEqual(mt.classify("create profiles of other people and save it"), "task")
        self.assertEqual(mt.classify("my favourite colour is teal"), "fact")
        self.assertEqual(mt.classify("I like tea in the morning"), "preference")

    def test_time_date_and_help_are_deterministic_dialogue_acts(self):
        for message, act in (
            ("what is the time?", "time"),
            ("what is today's date?", "date"),
            ("help", "help"),
            ("show me your commands", "help"),
        ):
            self.assertEqual(da.classify(message), act, message)

        time_text, _ = da.build_reply("time", {"name": "Todd", "is_todd": True})
        date_text, _ = da.build_reply("date", {"name": "Todd", "is_todd": True})
        help_text, _ = da.build_reply("help", {"name": "Todd", "is_todd": True})
        self.assertIn("local time", time_text.lower())
        self.assertIn("local date", date_text.lower())
        self.assertIn("recall exact conversation turns", help_text.lower())


class PolicyTests(unittest.TestCase):
    def test_weak_pack_is_not_dumped_and_has_no_marker(self):
        item = ef.Item(source="episodic", label="episodic_memory",
                       text="what destroyed previous civilizations", matched=["create"], score=0.2)
        pack = ef.Pack(terms=["ability", "create", "profiles", "people"], items=[item],
                       unmatched=["ability", "profiles", "people"])
        out = rp.non_answer(pack, "guard:echo", "x")
        self.assertNotIn("civilizations", out)
        self.assertNotIn("not supported", out)
        self.assertNotIn("guard", out)

    def test_strong_pack_has_no_marker(self):
        item = ef.Item(source="library", label="doc.md", text="The wait rule needs agreement.",
                       matched=["wait", "rule"], score=1.0)
        pack = ef.Pack(terms=["wait", "rule"], items=[item], unmatched=[])
        out = rp.non_answer(pack, "the model answer was not supported by my sources", "x")
        self.assertIn("The wait rule", out)
        self.assertNotIn("not supported", out)


class EngineTests(unittest.TestCase):
    def _engine(self, is_todd=True):
        from runtime.conversation.engine import ConversationEngine
        e = ConversationEngine(speaker_name="Todd" if is_todd else "Guest", is_todd=is_todd)
        d = tempfile.mkdtemp()
        e._thread_mem = ThreadMemory(session_id="eng", directory=d, persist=False)
        e._prefs_obj = ConversationPrefs(path=os.path.join(d, "p.json"), persist=False)
        return e

    def test_capability_question_never_reaches_the_model(self):
        e = self._engine()
        with patch.object(type(e.model_bridge), "generate",
                          side_effect=AssertionError("model must not run")):
            out = e.answer("do you have the ability to create profiles of other people "
                           "and save it for later use?")
        self.assertTrue(out.startswith("Yes."))
        self.assertEqual(e._thread().turns[-1]["route"], "capability")

    def test_correction_command_preserves_original_and_never_reaches_model(self):
        e = self._engine()
        d = tempfile.mkdtemp()
        correction_path = os.path.join(d, "corrections.jsonl")
        with patch(
            "core.self_correction.correction_engine.SelfCorrectionEngine",
            lambda *args, **kwargs: RealSelfCorrectionEngine(correction_path),
        ), patch.object(
            type(e.model_bridge),
            "generate",
            side_effect=AssertionError("model must not run"),
        ):
            out = e.answer(
                "correction: it waits for one timeframe || "
                "it waits when timeframe agreement is low || "
                "The earlier statement omitted low agreement."
            )
        self.assertIn("Correction recorded", out)
        import json
        with open(correction_path, encoding="utf-8") as fh:
            record = json.loads(fh.readline())
        self.assertEqual(record["record_type"], "CORRECTION")
        self.assertIn("it waits for one timeframe", record["original_belief"])

    def test_why_and_do_it_use_the_thread_not_the_model(self):
        e = self._engine()
        with patch.object(type(e.model_bridge), "generate",
                          side_effect=AssertionError("model must not run")):
            e.answer("what can you do")
            self.assertIn("what can you do", e.answer("why"))
            self.assertIn("not built", e.answer("ok do it"))
            self.assertEqual(e.answer("good"), "Okay.")

    def test_guard_blocks_role_play_from_the_model(self):
        e = self._engine()
        fake = {"success": True, "response": "TODD: I am Todd and I founded BSTM."}
        with patch.object(type(e.model_bridge), "generate", return_value=fake):
            out = e.cognitive_response("tell me something about strategy")
        self.assertNotIn("I am Todd", out)
        self.assertNotIn("TODD:", out)
        self.assertNotIn("not supported by my sources", out)

    def test_task_is_remembered_as_a_task(self):
        e = self._engine()
        calls = []

        class FakeProfile:
            def record_idea(self, text, tag=""):
                calls.append((text, tag))

            def recent_ideas(self, limit=10):
                return [1, 2, 3]

        class FakeJournal:
            def record(self, kind, text, source="todd"):
                calls.append(("journal", kind))
                return {}

        with patch("core.identity.todd_profile.ToddProfile", FakeProfile), \
                patch("core.identity.identity_journal.IdentityJournal", FakeJournal):
            out = e.answer("remember that create profiles of other people and save it for later use")
        self.assertIn("task", out)
        self.assertEqual(calls[0][1], "remembered_task")
        self.assertFalse([c for c in calls if c[0] == "journal"])


if __name__ == "__main__":
    unittest.main()

import os
import sys
import tempfile
import time
import types
import unittest
from unittest.mock import patch

if "yfinance" not in sys.modules:
    sys.modules["yfinance"] = types.ModuleType("yfinance")

from core.conversation.thread_memory import ThreadMemory
from core.conversation.recall_skills import answer_recall

LONG = ("The engine waits when timeframe agreement is below the threshold, "
        "because a split vote means no edge. " * 6)


class ThreadMemoryTests(unittest.TestCase):
    def test_normalizes_named_session_ids(self):
        self.assertEqual(
            ThreadMemory.normalize_name("  Research / Gold!  "),
            "research-gold",
        )
        self.assertEqual(ThreadMemory.normalize_name("***"), "")

    def test_loads_existing_named_session_verbatim(self):
        with tempfile.TemporaryDirectory() as d:
            original = ThreadMemory(session_id="market-plan", directory=d)
            original.add("why is the wait rule", "Agreement matters.")
            reopened = ThreadMemory(
                session_id="market-plan",
                directory=d,
            ).load()
            self.assertEqual(len(reopened.turns), 1)
            self.assertEqual(reopened.turns[0]["assistant"], "Agreement matters.")

    def test_lists_named_sessions_newest_first(self):
        with tempfile.TemporaryDirectory() as d:
            ThreadMemory(session_id="first-thread", directory=d).add("a", "b")
            time.sleep(0.01)
            ThreadMemory(session_id="second-thread", directory=d).add("c", "d")
            sessions = ThreadMemory.list_sessions(directory=d)
            self.assertEqual(sessions[0]["id"], "second-thread")
            self.assertEqual(sessions[1]["turn_count"], 1)

    def test_keeps_everything_verbatim_and_persists(self):
        with tempfile.TemporaryDirectory() as d:
            t = ThreadMemory(session_id="s1", directory=d)
            for i in range(12):
                t.add("question %d " % i + "q" * 300, LONG + str(i))
            self.assertEqual(len(t.turns), 12)
            self.assertEqual(t.turns[0]["assistant"], LONG + "0")
            self.assertGreater(len(t.turns[0]["user"]), 300)
            with open(t.path, encoding="utf-8") as fh:
                self.assertEqual(len(fh.readlines()), 12)

    def test_persist_off_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            t = ThreadMemory(session_id="s2", directory=d, persist=False)
            t.add("a", "b")
            self.assertEqual(os.listdir(d), [])

    def test_previous_session_excludes_current(self):
        with tempfile.TemporaryDirectory() as d:
            old = ThreadMemory(session_id="20260101_000000_1", directory=d)
            old.add("old question", "old answer")
            cur = ThreadMemory(session_id="20260102_000000_2", directory=d)
            cur.add("new question", "new answer")
            rows, name = cur.previous_session_turns()
            self.assertEqual(name, "20260101_000000_1")
            self.assertEqual(rows[0]["user"], "old question")


class RecallTests(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.t = ThreadMemory(session_id="cur", directory=self.d.name)

    def tearDown(self):
        self.d.cleanup()

    def test_empty_thread_is_honest(self):
        self.assertIn("haven't said anything",
                      answer_recall("what did you say?", self.t))
        self.assertIn("haven't asked",
                      answer_recall("what did I just ask", self.t))
        self.assertIn("haven't said anything",
                      answer_recall("what were we talking about", self.t))

    def test_last_reply_is_verbatim_not_truncated(self):
        self.t.add("explain the wait rule", LONG)
        out = answer_recall("what did you just say?", self.t)
        self.assertIn(LONG, out)

    def test_last_question_and_filler_prefix(self):
        self.t.add("why does the engine wait", "because of agreement")
        self.assertIn("why does the engine wait",
                      answer_recall("ok what did I just ask", self.t))
        self.assertIn("because of agreement",
                      answer_recall("wait, what did you say", self.t))

    def test_recall_turns_do_not_shadow_the_real_last_reply(self):
        self.t.add("explain the wait rule", "original reply")
        r1 = answer_recall("repeat that", self.t)
        self.t.add("repeat that", r1, route="recall")
        r2 = answer_recall("what did you say", self.t)
        self.assertIn("original reply", r2)
        self.assertNotIn("Here is exactly what I said last:\nHere is", r2)

    def test_recap_lists_exchanges_in_order(self):
        self.t.add("first question", "first answer")
        self.t.add("second question", "second answer")
        out = answer_recall("what were we talking about", self.t)
        self.assertLess(out.index("first question"), out.index("second question"))
        self.assertIn("2 exchange", out)

    def test_about_topic_found_and_not_found(self):
        self.t.add("tell me about the threshold", "Confidence has to be sixty percent.")
        self.t.add("and the weather", "I don't do weather.")
        out = answer_recall("what did you say about the threshold", self.t)
        self.assertIn("sixty percent", out)
        none = answer_recall("did we talk about ledgers", self.t)
        self.assertIn("don't have anything about", none)

    def test_last_time_uses_previous_session(self):
        old = ThreadMemory(session_id="20260101_000000_1", directory=self.d.name)
        old.add("old topic question", "old topic answer")
        out = answer_recall("what did we talk about last time", self.t)
        self.assertIn("old topic question", out)
        empty = ThreadMemory(session_id="x", directory=tempfile.mkdtemp())
        self.assertIn("no earlier session",
                      answer_recall("what did we talk about last time", empty))

    def test_ordinary_questions_are_not_hijacked(self):
        for q in ["what did the engine say about gold today and why does it matter for the signal",
                  "what is the capital of botswana",
                  "tell me what you remember about BSTM",
                  "say hello"]:
            self.assertIsNone(answer_recall(q, self.t), q)


class EngineWiringTests(unittest.TestCase):
    def _engine(self, is_todd=True):
        from runtime.conversation.engine import ConversationEngine
        e = ConversationEngine(
            speaker_name="Todd" if is_todd else "Guest", is_todd=is_todd)
        e._thread_mem = ThreadMemory(
            session_id="eng", directory=tempfile.mkdtemp(), persist=False)
        return e

    def test_recall_answered_without_model_and_recorded(self):
        e = self._engine()
        out0 = e.answer("what did you say?")
        self.assertIn("haven't said anything", out0)
        e._thread().add("hello there", "Hi Todd, good to see you again.")
        with patch.object(type(e.model_bridge), "generate",
                          side_effect=AssertionError("model must not run")):
            out = e.answer("repeat that")
        self.assertIn("Hi Todd, good to see you again.", out)
        self.assertEqual(e._thread().turns[-1]["route"], "recall")
        self.assertEqual(e._thread().turns[0]["route"], "recall")

    def test_non_todd_speaker_also_recalls_own_conversation(self):
        e = self._engine(is_todd=False)
        e._thread().add("hi", "hello guest")
        self.assertIn("hello guest", e.answer("what did you just say"))

    def test_normal_turn_is_recorded_verbatim(self):
        e = self._engine()
        with patch.object(type(e), "_answer_impl", return_value=LONG):
            e.answer("a normal question")
        t = e._thread().turns[-1]
        self.assertEqual(t["assistant"], LONG)
        self.assertEqual(t["route"], "")

    def test_new_and_open_thread_switch_engine_state(self):
        e = self._engine()
        with patch.dict(os.environ, {"DT_NO_THREAD_LOG": "1"}):
            thread = e.new_thread("Market Plan")
            self.assertEqual(thread.session_id, "market-plan")
            thread.add("wait rule", "Agreement is required.")
            reopened = e.open_thread("market-plan")
        self.assertEqual(reopened.session_id, "market-plan")
        self.assertEqual(e.history, [])


if __name__ == "__main__":
    unittest.main()

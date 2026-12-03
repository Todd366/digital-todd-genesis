"""Patch 056: chat vs recall routing, reasoning notes, model settings, speed tool."""
import json
import os
import sys
import tempfile
import threading
import types
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest.mock import patch

if "yfinance" not in sys.modules:
    sys.modules["yfinance"] = types.ModuleType("yfinance")

from core.conversation import continuations as ct
from core.conversation import routing as rt
from core.conversation.preferences import ConversationPrefs
from core.conversation.thread_memory import ThreadMemory
from core.intelligence import model_settings as ms
from core.precision import evidence_first as ef


def pack(terms, unmatched=(), n_items=1):
    items = [ef.Item(source="library", label="doc.md", text="x", matched=list(terms), score=1.0)
             for _ in range(n_items)]
    return ef.Pack(terms=list(terms), items=items, unmatched=list(unmatched))


class RoutingTests(unittest.TestCase):
    def test_explicit_recall_cues(self):
        for m in ["what do you know about the open learning loop",
                  "what did I say about civilizations", "according to the v3 document",
                  "search the library for entropy"]:
            self.assertEqual(rt.decide(m, pack(["a"]))["route"], "recall", m)

    def test_strong_library_match_is_recall(self):
        d = rt.decide("open learning loop framework", pack(["open", "learning", "loop"]))
        self.assertEqual(d["route"], "recall")

    def test_conversation_is_chat_even_with_a_weak_match(self):
        p = pack(["think", "patience"], unmatched=["patience"])
        for m in ["what do you think about patience", "let's plan the week",
                  "I want to talk about my day"]:
            self.assertEqual(rt.decide(m, p)["route"], "chat", m)

    def test_junk_overlap_is_chat(self):
        p = pack(["create", "profiles", "people"], unmatched=["profiles", "people"])
        self.assertEqual(rt.decide("create something fun", p)["route"], "chat")

    def test_factual_lookup_is_recall_even_when_nothing_matches(self):
        p = pack(["fribblewump"], unmatched=["fribblewump"], n_items=0)
        for m in ["what is a fribblewump", "who is Sam", "define entropy", "tell me about bstm-x",
                  "show me wonders", "find my notes on gold"]:
            self.assertEqual(rt.decide(m, p)["route"], "recall", m)
        self.assertEqual(rt.decide("what do you think about patience", p)["route"], "chat")

    def test_strong_match_does_not_turn_conversation_into_a_lookup(self):
        p = pack(["talk", "create", "profiles", "people"])
        for m in ["let's talk about creating profiles of people",
                  "I think we should create profiles of people"]:
            self.assertEqual(rt.decide(m, p)["route"], "chat", m)
        self.assertEqual(rt.decide("profiles of people", p)["route"], "recall")

    def test_own_phrase_is_recall(self):
        p = pack(["wonders"])
        p.phrase_item = p.items[0]
        self.assertEqual(rt.decide("show me wonders", p)["route"], "recall")

    def test_reasons_are_reported(self):
        d = rt.decide("hello there", None)
        self.assertEqual(d["route"], "chat")
        self.assertTrue(d["reasons"])


class ContinuationNotesTests(unittest.TestCase):
    def test_why_uses_recorded_notes(self):
        t = ThreadMemory(session_id="n", directory=tempfile.mkdtemp(), persist=False)
        t.add("I think patience matters", "Patience helps.", "",
              notes=["read your message", "route: chat", "library: 0 match(es)"])
        out = ct.answer("why", t)
        self.assertIn("What I did: read your message; route: chat", out)

    def test_notes_are_optional_and_capped(self):
        t = ThreadMemory(session_id="n2", directory=tempfile.mkdtemp(), persist=False)
        row = t.add("a", "b", "", notes=[str(i) for i in range(20)])
        self.assertEqual(len(row["notes"]), 8)
        self.assertNotIn("notes", t.add("c", "d", ""))


class SettingsTests(unittest.TestCase):
    def test_defaults_unchanged(self):
        self.assertEqual(ms.resolve({}, 2000), (768, 80, ""))

    def test_larger_context_accepted_with_enough_ram(self):
        ctx, mt, note = ms.resolve({"DT_CTX": "2048", "DT_MAX_TOKENS": "160"}, 1500)
        self.assertEqual((ctx, mt, note), (2048, 160, ""))

    def test_larger_context_refused_when_ram_is_low(self):
        ctx, mt, note = ms.resolve({"DT_CTX": "2048"}, 500)
        self.assertEqual(ctx, 768)
        self.assertIn("refused", note)

    def test_threads_setting(self):
        self.assertEqual(ms.threads({}), 6)
        self.assertEqual(ms.threads({"DT_THREADS": "4"}), 4)
        self.assertEqual(ms.threads({"DT_THREADS": "0"}), 1)
        self.assertEqual(ms.threads({"DT_THREADS": "99"}), 8)
        self.assertEqual(ms.threads({"DT_THREADS": "x"}), 6)

    def test_llama_args_whitelist(self):
        self.assertEqual(ms.llama_extra({}), [])
        self.assertEqual(ms.llama_extra({"DT_LLAMA_ARGS": "--no-mmap"}), ["--no-mmap"])
        self.assertEqual(ms.llama_extra({"DT_LLAMA_ARGS": "--mlock -b 99999 -ub 8"}),
                         ["--mlock", "-b", "2048", "-ub", "32"])
        self.assertEqual(ms.llama_extra({"DT_LLAMA_ARGS": "--evil rm -b x --no-mmap --no-mmap"}),
                         ["--no-mmap"])

    def test_bad_values_and_limits(self):
        self.assertEqual(ms.resolve({"DT_CTX": "abc"}, 2000)[0], 768)
        self.assertEqual(ms.resolve({"DT_CTX": "99999"}, 99999)[0], 4096)
        self.assertEqual(ms.resolve({"DT_MAX_TOKENS": "400"}, 2000)[1], 384)
        self.assertEqual(ms.resolve({"DT_CTX": "512", "DT_MAX_TOKENS": "400"}, 2000)[1], 256)


class _Fake(BaseHTTPRequestHandler):
    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length", 0)))
        body = json.dumps({"timings": {"prompt_n": 100, "prompt_ms": 5000,
                                       "predicted_n": 20, "predicted_ms": 4000}}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


class SpeedToolTests(unittest.TestCase):
    def test_measure_and_recommend(self):
        from tools import model_speed as sp
        srv = HTTPServer(("127.0.0.1", 0), _Fake)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            r = sp.measure("http://127.0.0.1:%d" % srv.server_port, 200)
        finally:
            srv.shutdown()
        self.assertAlmostEqual(r["prefill_tps"], 20.0, places=1)
        self.assertAlmostEqual(r["gen_tps"], 5.0, places=1)
        self.assertEqual(sp.recommend(20.0, 5.0, target=60), 768)
        self.assertEqual(sp.recommend(200.0, 10.0, target=60), 2048)
        self.assertEqual(sp.recommend(0.0, 0.0), 768)


class EngineRoutingTests(unittest.TestCase):
    def _engine(self):
        from runtime.conversation.engine import ConversationEngine
        e = ConversationEngine(speaker_name="Todd", is_todd=True)
        d = tempfile.mkdtemp()
        e._thread_mem = ThreadMemory(session_id="r", directory=d, persist=False)
        e._prefs_obj = ConversationPrefs(path=os.path.join(d, "p.json"), persist=False)
        return e

    def test_chat_answer_has_no_source_dump_and_records_its_route(self):
        e = self._engine()
        fake = {"success": True, "response": "Patience is a skill you can train."}
        with patch.object(type(e.model_bridge), "generate", return_value=fake):
            out = e.answer("I think patience matters, what do you think?")
        self.assertIn("Patience is a skill", out)
        self.assertNotIn("From my sources", out)
        self.assertNotIn("Sources:", out)
        why = e.answer("why")
        self.assertIn("route: chat", why)

    def test_chat_with_rejected_model_text_shows_no_sources(self):
        e = self._engine()
        fake = {"success": True, "response": "TODD: I am Todd and I founded BSTM."}
        with patch.object(type(e.model_bridge), "generate", return_value=fake):
            out = e.answer("let's talk about creating profiles of people")
        self.assertNotIn("TODD:", out)
        self.assertNotIn("From my sources", out)
        self.assertNotIn("not supported", out)


if __name__ == "__main__":
    unittest.main()

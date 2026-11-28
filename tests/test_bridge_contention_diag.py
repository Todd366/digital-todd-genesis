import json
import os
import sys
import tempfile
import threading
import time
import types
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest.mock import MagicMock, patch

if "yfinance" not in sys.modules:
    sys.modules["yfinance"] = types.ModuleType("yfinance")

def make_handler(state):
    """Per-test handler: stale handler threads from an earlier test can only touch
    that test's own counters (device run 2026-11-09: shared state made
    test_warmup_and_generate_never_overlap flaky)."""
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            n = int(self.headers.get("Content-Length", 0))
            self.rfile.read(n)
            with lock:
                state["active"] += 1
                state["calls"] += 1
                state["max_active"] = max(state["max_active"], state["active"])
            time.sleep(state["delay"])
            with lock:
                state["active"] -= 1
            body = json.dumps({"content": "ok answer", "timings": {
                "cache_n": 0, "prompt_n": 5, "prompt_ms": 1.0,
                "predicted_n": 1, "predicted_ms": 1.0}}).encode()
            try:
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except Exception:
                pass

        def log_message(self, *a):
            pass

    return Handler


class BridgeContentionTests(unittest.TestCase):
    def setUp(self):
        self.state = {"active": 0, "max_active": 0, "calls": 0, "delay": 0.4}
        self.srv = ThreadingHTTPServer(
            ("127.0.0.1", 0), make_handler(self.state))
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        os.environ.pop("DT_NO_WARMUP", None)

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        os.environ["DT_NO_WARMUP"] = "1"

    def _bridge(self):
        from core.intelligence.model_bridge import ModelBridge
        mb = ModelBridge()
        mb.server_url = "http://127.0.0.1:%d" % self.srv.server_port
        mb.connected = True
        mb.set_speaker("Todd", True)
        mb._log_call = MagicMock()
        return mb

    def test_warmup_and_generate_never_overlap(self):
        mb = self._bridge()
        t = mb.warm_up_async()
        time.sleep(0.1)
        r = mb.generate("what is gold")
        t.join(10)
        self.assertTrue(r["success"])
        self.assertEqual(self.state["calls"], 2)
        self.assertEqual(self.state["max_active"], 1)

    def test_generate_reports_wait_and_diag_fields(self):
        mb = self._bridge()
        t = mb.warm_up_async()
        time.sleep(0.1)
        mb.generate("what is gold")
        t.join(10)
        ok = [c for c in mb._log_call.call_args_list if c[0][0] == "ok"][0]
        extra = ok[1]["extra"]
        self.assertIn("waited=", extra)
        self.assertIn("sys_sha=", extra)
        self.assertIn("prof_sha=", extra)

    def test_busy_when_slot_never_frees(self):
        mb = self._bridge()
        mb.queue_wait = 0.2
        mb._gen_lock.acquire()
        try:
            r = mb.generate("what is gold")
        finally:
            mb._gen_lock.release()
        self.assertFalse(r["success"])
        self.assertEqual(self.state["calls"], 0)
        self.assertEqual(mb._log_call.call_args[0][0], "busy")

    def test_timeout_path_logs_and_releases_slot(self):
        self.state["delay"] = 1.5
        mb = self._bridge()
        mb.timeout = 0.4
        r = mb.generate("what is gold")
        self.assertFalse(r["success"])
        self.assertIn("timed out", r["response"])
        self.assertEqual(mb._log_call.call_args[0][0], "timeout")
        self.assertIn("waited=", mb._log_call.call_args[1]["extra"])
        self.assertTrue(mb._gen_lock.acquire(timeout=0.1))
        mb._gen_lock.release()

    def test_profile_and_journal_frozen_within_session(self):
        mb = self._bridge()
        vals = iter(["PROFILE-A", "PROFILE-B", "PROFILE-C"])
        with patch.object(type(mb.todd_profile), "as_prompt_line",
                          side_effect=lambda *a, **k: next(vals)):
            first = mb._runtime_system_prompt()
            second = mb._runtime_system_prompt()
            self.assertIn("PROFILE-A", first)
            self.assertEqual(first, second)
            mb.set_speaker("Todd", True)
            third = mb._runtime_system_prompt()
            self.assertIn("PROFILE-B", third)


class DiagTests(unittest.TestCase):
    def test_parse_meminfo(self):
        from core.intelligence import bridge_diag as bd
        m = bd.parse_meminfo("MemAvailable:  2048000 kB\nSwapFree: 0 kB\n")
        self.assertEqual(m["MemAvailable"], 2000)
        self.assertEqual(m["SwapFree"], 0)

    def test_prefix_sha_ignores_cycle_tail(self):
        from core.intelligence import bridge_diag as bd
        a = bd.prefix_sha("abc\n\nCycle: 10.\n")
        b = bd.prefix_sha("abc\n\nCycle: 11.\n")
        c = bd.prefix_sha("abd\n\nCycle: 10.\n")
        self.assertEqual(a, b)
        self.assertNotEqual(a, c)

    def test_read_proc_stat_own_process(self):
        from core.intelligence import bridge_diag as bd
        s = bd.read_proc_stat(os.getpid())
        self.assertIsNotNone(s)
        self.assertIn("majflt", s)
        self.assertIsNone(bd.read_proc_stat(None))

    def test_sampler_writes_log_and_summary(self):
        from core.intelligence import bridge_diag as bd
        with tempfile.TemporaryDirectory() as d, \
                patch.dict(os.environ, {"DT_LOG_DIR": d}):
            s = bd.Sampler("t", interval=0.1, pid=os.getpid(), enable=True)
            s.start()
            time.sleep(0.35)
            s.stop()
            text = open(os.path.join(d, "model_diag.log")).read()
            self.assertIn("label=t start", text)
            self.assertIn("label=t stop", text)
            self.assertIn("majflt_delta=", s.summary())

    def test_sampler_disabled_is_silent(self):
        from core.intelligence import bridge_diag as bd
        with tempfile.TemporaryDirectory() as d, \
                patch.dict(os.environ, {"DT_LOG_DIR": d}):
            s = bd.Sampler("t", enable=False)
            s.start(); s.stop()
            self.assertEqual(s.summary(), "")
            self.assertFalse(os.path.exists(os.path.join(d, "model_diag.log")))


if __name__ == "__main__":
    unittest.main()

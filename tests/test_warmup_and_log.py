import json
import os
import sys
import threading
import types
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from unittest.mock import MagicMock, patch

if "yfinance" not in sys.modules:
    sys.modules["yfinance"] = types.ModuleType("yfinance")

RECEIVED = []


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        RECEIVED.append(json.loads(self.rfile.read(n).decode()))
        body = json.dumps({"content": "", "timings": {
            "cache_n": 0, "prompt_n": 5, "prompt_ms": 12.0,
            "predicted_n": 1, "predicted_ms": 3.0}}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


class WarmupTests(unittest.TestCase):
    def setUp(self):
        RECEIVED.clear()
        self.srv = HTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def tearDown(self):
        self.srv.shutdown()

    def _bridge(self):
        from core.intelligence.model_bridge import ModelBridge
        mb = ModelBridge()
        mb.server_url = "http://127.0.0.1:%d" % self.srv.server_port
        mb.connected = True
        mb.set_speaker("Todd", True)
        mb._log_call = MagicMock()
        return mb

    def test_warm_up_sends_cacheable_system_prefix(self):
        mb = self._bridge()
        os.environ.pop("DT_NO_WARMUP", None)
        self.assertTrue(mb.warm_up())
        req = RECEIVED[0]
        self.assertTrue(req["cache_prompt"])
        self.assertEqual(req["n_predict"], 1)
        self.assertTrue(req["prompt"].startswith("<|im_start|>system"))
        args = mb._log_call.call_args[0]
        self.assertEqual(args[0], "warmup")
        self.assertEqual(args[3]["prompt_n"], 5)

    def test_warm_up_disabled_by_env_or_not_connected(self):
        mb = self._bridge()
        with patch.dict(os.environ, {"DT_NO_WARMUP": "1"}):
            self.assertFalse(mb.warm_up())
        os.environ.pop("DT_NO_WARMUP", None)
        mb.connected = False
        self.assertFalse(mb.warm_up())
        self.assertEqual(RECEIVED, [])

    def test_warm_up_async_returns_thread(self):
        mb = self._bridge()
        os.environ.pop("DT_NO_WARMUP", None)
        t = mb.warm_up_async()
        t.join(10)
        self.assertFalse(t.is_alive())
        self.assertEqual(len(RECEIVED), 1)

    def test_log_line_carries_timings_and_memory(self):
        from core.intelligence.model_bridge import ModelBridge
        mb = ModelBridge()
        s = mb._timing_suffix({"cache_n": 439, "prompt_n": 13,
                               "prompt_ms": 1744.6, "predicted_n": 6,
                               "predicted_ms": 964.9})
        self.assertIn("cache_n=439", s)
        self.assertIn("prompt_n=13", s)
        self.assertIn("mem_avail_mb=", s)

    def test_engine_init_starts_warmup(self):
        with patch("core.intelligence.model_bridge.ModelBridge.connect",
                   return_value=True), patch(
                "core.intelligence.model_bridge.ModelBridge."
                "warm_up_async") as w:
            from runtime.conversation.engine import ConversationEngine
            ConversationEngine(speaker_name="Todd", is_todd=True)
        w.assert_called_once()


if __name__ == "__main__":
    unittest.main()

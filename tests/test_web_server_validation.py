import io
import json
import sys
import threading
import time
import types
import unittest
import os
import tempfile
from pathlib import Path
from unittest.mock import patch

if "yfinance" not in sys.modules:
    sys.modules["yfinance"] = types.ModuleType("yfinance")

from interfaces.web.server import (
    DigitalToddHandler,
    MAX_REQUEST_BYTES,
    _parse_chat_request,
    _parse_chat_payload,
    _parse_session_request,
)


class ChatRequestParserTests(unittest.TestCase):
    def test_chat_payload_accepts_optional_session_id(self):
        status, message, session_id = _parse_chat_payload(
            b'{"message":"hello","session_id":"market-plan"}'
        )
        self.assertEqual(status, 200)
        self.assertEqual(message, "hello")
        self.assertEqual(session_id, "market-plan")

    def test_session_request_requires_string_name_when_present(self):
        self.assertEqual(_parse_session_request(b'{"name":"Market Plan"}'),
                         (200, "Market Plan"))
        self.assertEqual(_parse_session_request(b'{"name":42}')[0], 400)

    def test_valid_message_is_trimmed(self):
        status, message = _parse_chat_request(
            b'{"message":"  hello Digital Todd  "}'
        )
        self.assertEqual(status, 200)
        self.assertEqual(message, "hello Digital Todd")

    def test_invalid_json_and_invalid_utf8_are_rejected(self):
        self.assertEqual(_parse_chat_request(b"{")[0], 400)
        self.assertEqual(_parse_chat_request(b"\xff")[0], 400)

    def test_non_object_payload_is_rejected(self):
        self.assertEqual(_parse_chat_request(b'["hello"]')[0], 400)
        self.assertEqual(_parse_chat_request(b'null')[0], 400)

    def test_message_must_be_a_nonempty_string(self):
        for payload in (
            b"{}",
            b'{"message":null}',
            b'{"message":42}',
            b'{"message":["hello"]}',
            b'{"message":"   "}',
        ):
            with self.subTest(payload=payload):
                self.assertEqual(_parse_chat_request(payload)[0], 400)


class ChatHandlerBoundaryTests(unittest.TestCase):
    def make_handler(self, length, body=b""):
        handler = DigitalToddHandler.__new__(DigitalToddHandler)
        handler.path = "/api/chat"
        handler.headers = {"Content-Length": str(length)}
        handler.rfile = io.BytesIO(body)
        self.responses = []
        handler._send_json = lambda status, payload: self.responses.append(
            (status, payload)
        )
        return handler

    def test_oversized_body_is_rejected_before_reading(self):
        handler = self.make_handler(MAX_REQUEST_BYTES + 1)
        handler.do_POST()
        self.assertEqual(self.responses[0][0], 413)
        self.assertEqual(handler.rfile.tell(), 0)

    def test_negative_content_length_is_rejected(self):
        handler = self.make_handler(-1)
        handler.do_POST()
        self.assertEqual(self.responses[0][0], 400)
        self.assertEqual(handler.rfile.tell(), 0)

    def test_invalid_body_returns_client_error(self):
        body = json.dumps({"message": 12}).encode("utf-8")
        handler = self.make_handler(len(body), body)
        handler.do_POST()
        self.assertEqual(self.responses[0][0], 400)

    def test_new_session_endpoint_returns_session_id(self):
        class SessionEngine:
            def new_thread(self, name):
                class Thread:
                    session_id = "market-plan"
                    turns = []
                return Thread()

        body = json.dumps({"name": "Market Plan"}).encode("utf-8")
        handler = self.make_handler(len(body), body)
        handler.path = "/api/session/new"
        handler.engine = SessionEngine()
        handler.do_POST()
        self.assertEqual(self.responses[0][0], 200)
        self.assertEqual(self.responses[0][1]["session_id"], "market-plan")

    def test_shared_engine_turns_are_serialized(self):
        class ConcurrentEngine:
            def __init__(self):
                self.active = 0
                self.max_active = 0
                self.guard = threading.Lock()

            def answer(self, message):
                with self.guard:
                    self.active += 1
                    self.max_active = max(self.max_active, self.active)
                time.sleep(0.03)
                with self.guard:
                    self.active -= 1
                return message

        engine = ConcurrentEngine()
        barrier = threading.Barrier(2)
        errors = []

        def send(message):
            body = json.dumps({"message": message}).encode("utf-8")
            handler = self.make_handler(len(body), body)
            handler.engine = engine
            handler._send_streamed_text = lambda response: None
            barrier.wait()
            try:
                handler.do_POST()
            except Exception as exc:
                errors.append(exc)

        workers = [
            threading.Thread(target=send, args=("first",)),
            threading.Thread(target=send, args=("second",)),
        ]
        for worker in workers:
            worker.start()
        for worker in workers:
            worker.join()

        self.assertEqual(errors, [])
        self.assertEqual(engine.max_active, 1)


class CaretakerHandlerTests(unittest.TestCase):
    def make_handler(self, is_todd):
        handler = DigitalToddHandler.__new__(DigitalToddHandler)
        handler.path = "/api/caretaker"
        handler.responses = []
        handler._send_json = lambda status, payload: handler.responses.append(
            (status, payload)
        )
        handler.engine = type("Engine", (), {})()
        handler.engine.model_bridge = type("Bridge", (), {})()
        handler.engine.model_bridge.speaker = type(
            "Speaker", (), {"is_todd": is_todd}
        )()
        return handler

    def test_caretaker_status_is_hidden_from_guests(self):
        handler = self.make_handler(False)
        handler.do_GET()
        self.assertEqual(handler.responses[0][0], 403)
        self.assertIn("Todd", handler.responses[0][1]["error"])

    def test_caretaker_status_reports_local_persistence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch("core.paths.dt_path", side_effect=lambda relative: str(root / relative)):
                handler = self.make_handler(True)
                handler.do_GET()
        status, payload = handler.responses[0]
        self.assertEqual(status, 200)
        self.assertEqual(payload["status"], "ok")
        self.assertIn("work_items", payload)
        self.assertIn("quiet_topics", payload)
        self.assertIn("focus", payload)


if __name__ == "__main__":
    unittest.main()

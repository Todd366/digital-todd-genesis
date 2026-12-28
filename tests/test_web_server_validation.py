import io
import json
import sys
import threading
import time
import types
import unittest
from unittest.mock import patch

if "yfinance" not in sys.modules:
    sys.modules["yfinance"] = types.ModuleType("yfinance")

from interfaces.web.server import (
    DigitalToddHandler,
    MAX_REQUEST_BYTES,
    _parse_chat_request,
)


class ChatRequestParserTests(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()

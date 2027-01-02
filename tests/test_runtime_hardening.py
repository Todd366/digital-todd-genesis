import io
import json
import unittest
from unittest.mock import MagicMock

from interfaces.web.server import (
    DigitalToddHandler,
    _parse_chat_request,
)


class RuntimeHardeningTests(unittest.TestCase):
    def test_status_route_reports_model_state(self):
        handler = DigitalToddHandler.__new__(DigitalToddHandler)
        handler.engine = MagicMock()
        handler.engine.model_bridge.connected = True
        handler.engine.model_bridge.model_name = "Qwen"
        handler.engine.model_bridge.context_size = 768
        handler.engine.model_bridge.max_tokens = 80
        handler.responses = []
        handler._send_json = lambda status, payload: handler.responses.append(
            (status, payload)
        )

        handler.path = "/api/status"
        handler.do_GET()

        status, payload = handler.responses[0]
        self.assertEqual(status, 200)
        self.assertTrue(payload["connected"])
        self.assertTrue(payload["local"])

    def test_health_route_is_local_and_ready(self):
        handler = DigitalToddHandler.__new__(DigitalToddHandler)
        handler.responses = []
        handler._send_json = lambda status, payload: handler.responses.append(
            (status, payload)
        )
        handler.path = "/api/health"
        handler.do_GET()
        status, payload = handler.responses[0]
        self.assertEqual(status, 200)
        self.assertIn(payload["status"], ("ok", "degraded"))
        self.assertEqual(payload["service"], "digital-todd")
        self.assertTrue(payload["local"])

    def test_chat_parser_still_rejects_controlled_payloads(self):
        status, message = _parse_chat_request(
            b'{"message":"  keep this  "}'
        )
        self.assertEqual(status, 200)
        self.assertEqual(message, "keep this")
        self.assertEqual(_parse_chat_request(b"\xff")[0], 400)


if __name__ == "__main__":
    unittest.main()

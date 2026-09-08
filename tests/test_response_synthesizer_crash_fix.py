"""
Regression test for patch 023 -- response_synthesizer.py crashed
with AttributeError: 'str' object has no attribute 'get' any time
it reached the model-bridge-output branch, because
trace["model_bridge"]["result"] is always a plain string (set
directly in runtime/conversation/engine.py from
_clean_model_output()'s return value), never a dict with a
"response" key. Live-tested crash: typing bare "why" killed the
whole CLI session.
"""

import sys
import unittest

sys.path.insert(0, ".")

from core.conversation.response_synthesizer import ResponseSynthesizer


class TestResponseSynthesizerDoesNotCrashOnStringResult(unittest.TestCase):

    def test_empty_string_result_does_not_crash(self):
        rs = ResponseSynthesizer()
        trace = {
            "input": "why",
            "workspace": {
                "confidence": 0.5, "evidence": [], "entities": []
            },
            "model_bridge": {
                "connected": True, "invoked": True, "result": "",
            },
        }
        # must not raise
        result = rs.synthesize(trace)
        self.assertTrue(result)

    def test_real_string_result_is_returned_directly(self):
        rs = ResponseSynthesizer()
        trace = {
            "input": "why",
            "workspace": {
                "confidence": 0.5, "evidence": [], "entities": []
            },
            "model_bridge": {
                "connected": True,
                "invoked": True,
                "result": "Because gravity pulls things down.",
            },
        }
        result = rs.synthesize(trace)
        self.assertEqual(
            result, "Because gravity pulls things down."
        )

    def test_missing_model_bridge_key_does_not_crash(self):
        rs = ResponseSynthesizer()
        trace = {
            "input": "why",
            "workspace": {
                "confidence": 0.5, "evidence": [], "entities": []
            },
        }
        result = rs.synthesize(trace)
        self.assertTrue(result)


if __name__ == "__main__":
    unittest.main()

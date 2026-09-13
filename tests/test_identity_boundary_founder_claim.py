"""
Regression test for patch 025 -- identity boundary guard didn't
catch the model claiming Todd's ROLE (founder/creator) in first
person without literally saying "I am Todd". Live-tested real
violation: "I am Digital Todd Genesis, the founder and creator of
this platform."
"""

import sys
import unittest

sys.path.insert(0, ".")

from core.intelligence.model_bridge import ModelBridge


class TestFounderClaimCaught(unittest.TestCase):

    def setUp(self):
        self.bridge = ModelBridge.__new__(ModelBridge)

    def test_real_transcript_violation_is_caught(self):
        bad = (
            "I am Digital Todd Genesis, the founder and creator "
            "of this platform."
        )
        result = self.bridge._enforce_identity_boundary(bad)
        self.assertIn("identity-boundary correction", result)

    def test_i_founded_bstm_is_caught(self):
        bad = "I founded BSTM back in 2019."
        result = self.bridge._enforce_identity_boundary(bad)
        self.assertIn("identity-boundary correction", result)

    def test_i_built_bstm_is_caught(self):
        bad = "I built BSTM from the ground up."
        result = self.bridge._enforce_identity_boundary(bad)
        self.assertIn("identity-boundary correction", result)

    def test_legitimate_response_passes_through_unchanged(self):
        good = (
            "Todd is the founder of BSTM. I'm Digital Todd, "
            "built by him."
        )
        result = self.bridge._enforce_identity_boundary(good)
        self.assertEqual(result, good)


if __name__ == "__main__":
    unittest.main()

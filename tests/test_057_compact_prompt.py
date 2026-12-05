"""Patch 057: compact system prompt (about 40 % of the old size), identity boundary kept."""
import os
import sys
import types
import unittest
from unittest.mock import patch

if "yfinance" not in sys.modules:
    sys.modules["yfinance"] = types.ModuleType("yfinance")

from core.identity import compact_prompt as cp
from core.intelligence.model_bridge import ModelBridge

IDENT = ("I am Digital Todd Genesis, version 0.8. Capabilities: perception, memory, reasoning. "
         "Known limitations: small_local_model_1_5b. I have completed 5 cycles, on cycle 5.")
LONG_PROFILE = "Recent recurring topics in conversation with Todd: " + ", ".join(
    "topic%d" % i for i in range(120))
LONG_JOURNAL = "IDENTITY JOURNAL (your own growth with Todd): " + "entry " * 80


class CompactTests(unittest.TestCase):
    def test_todd_prompt_is_short_and_keeps_the_boundary(self):
        out = cp.build(IDENT, True, "Todd", "v", LONG_PROFILE, LONG_JOURNAL)
        self.assertLess(len(out), 1000)
        for needle in ["Digital Todd Genesis (v0.8)", "speaking with Todd, your founder",
                       "not Todd", "Anthropic", "do not know", "feelings"]:
            self.assertIn(needle, out)
        self.assertNotIn("Cycle", out)
        self.assertNotIn("Capabilities", out)

    def test_guest_prompt_does_not_call_the_guest_todd(self):
        out = cp.build(IDENT, False, "Sam", "v", "", "")
        self.assertIn("speaking with Sam, who is NOT Todd", out)
        self.assertNotIn("your founder", out)

    def test_caps_cut_on_a_word_and_keep_short_text_whole(self):
        self.assertEqual(cp.cap("short text", 50), "short text")
        out = cp.cap("alpha beta gamma delta", 12)
        self.assertEqual(out, "alpha beta.")
        self.assertLessEqual(len(cp.cap(LONG_PROFILE, cp.PROFILE_CAP)), cp.PROFILE_CAP + 1)

    def test_prefix_is_stable_between_turns(self):
        a = cp.build(IDENT, True, "Todd", "v", "profile A", "journal A")
        b = cp.build(IDENT.replace("on cycle 5", "on cycle 99"), True, "Todd", "v",
                     "profile A", "journal A")
        self.assertEqual(a, b)


class BridgeTests(unittest.TestCase):
    def test_default_is_compact_and_env_restores_full(self):
        b = ModelBridge()
        with patch.dict(os.environ, {"DT_PROMPT": "compact"}):
            compact = b._runtime_system_prompt()
        with patch.dict(os.environ, {"DT_PROMPT": "full"}):
            full = b._runtime_system_prompt()
        self.assertLess(len(compact), len(full) * 0.6)
        self.assertIn("RULES:", full)


if __name__ == "__main__":
    unittest.main()

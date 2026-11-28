#!/usr/bin/env python3
"""
Patch 041 -- "who am I to you" gets a real, deterministic answer.

Evidence: in the 2026-10-16 session "who am I to you" matched no route,
went to the local model, and timed out after 240 s.

Adds engine._answer_who_am_i() and a route placed before the
"identity questions about Todd" route:
  - verified/declared Todd  -> who Todd is to Digital Todd, built from
    the real journal + profile counters (nothing invented)
  - any other speaker       -> named guest, no private memory, no
    Todd-only actions

Run from repo root: python3 patch_041_speaker_relationship.py
Requires patches 037-040. Idempotent; backup <file>.041.bak.
"""
import os
import py_compile
import shutil
import subprocess
import sys

ENGINE = "runtime/conversation/engine.py"
TEST_FILE = "tests/test_who_am_i.py"
TEST_SRC = '''import sys
import types
import unittest
from unittest.mock import MagicMock, patch

if "yfinance" not in sys.modules:
    sys.modules["yfinance"] = types.ModuleType("yfinance")


def make_engine(name, is_todd):
    with patch("core.intelligence.model_bridge.ModelBridge.connect",
               return_value=True):
        from runtime.conversation.engine import ConversationEngine
        return ConversationEngine(speaker_name=name, is_todd=is_todd)


PHRASES = [
    "who am I to you",
    "who am i",
    "what am I to you",
    "do you know who I am",
    "do you know me",
]


class WhoAmITests(unittest.TestCase):
    def test_todd_gets_relationship_without_model(self):
        for phrase in PHRASES:
            eng = make_engine("Todd", True)
            eng.model_bridge.generate = MagicMock()
            out = eng.answer(phrase)
            eng.model_bridge.generate.assert_not_called()
            self.assertIn("Todd", out, phrase)
            self.assertIn("founder of BSTM", out, phrase)
            self.assertIn("Digital Todd", out, phrase)

    def test_guest_is_not_told_they_are_todd(self):
        eng = make_engine("Alice", False)
        eng.model_bridge.generate = MagicMock()
        out = eng.answer("who am I to you")
        eng.model_bridge.generate.assert_not_called()
        self.assertIn("Alice", out)
        self.assertIn("guest", out.lower())
        self.assertNotIn("founder of BSTM", out)


if __name__ == "__main__":
    unittest.main()
'''

EDITS = [
    (ENGINE,
     """    def _answer_who_is_todd(self):
""",
     """    def _answer_who_am_i(self):
        \"\"\"Who the current speaker is to Digital Todd (no model).\"\"\"

        if not self._speaker_is_todd():
            _name = self._speaker_name()
            return (
                f"You are {_name}, a guest in this session. I do not "
                "treat you as Todd, so I do not share his private "
                "memory or run Todd-only actions for you. I can still "
                "answer questions about BSTM and what is publicly "
                "recorded."
            )

        _facts = []

        try:
            from core.identity.identity_journal import IdentityJournal
            _s = IdentityJournal().stats()
            if _s["entries"]:
                _line = (
                    f"my identity journal holds {_s['entries']} entries "
                    f"since {_s['first_ts'][:10]}"
                )
                if _s["sessions"]:
                    _line += (
                        f", including {_s['sessions']} sessions with you"
                    )
                _facts.append(_line)
        except Exception as _exc:
            import sys as _sys
            print(f"[who_am_i] journal read failed: {_exc}",
                  file=_sys.stderr)

        try:
            from core.identity.todd_profile import ToddProfile
            _n = len(ToddProfile().recent_ideas(limit=200))
            if _n:
                _facts.append(f"I have {_n} ideas on record that you raised")
        except Exception as _exc:
            import sys as _sys
            print(f"[who_am_i] profile read failed: {_exc}",
                  file=_sys.stderr)

        _tail = (
            " What I can verify about us: " + "; ".join(_facts) + "."
            if _facts else ""
        )

        return (
            "You are Todd (Thobo Atlang Mosanako), the founder of BSTM "
            "and the person who builds me, Digital Todd Genesis. You "
            "own my direction: you decide, I build and keep the record "
            "of why decisions were made. I treat this session as "
            "yours only while you are the speaker I was started for."
            + _tail
        )

    def _answer_who_is_todd(self):
""",
     "def _answer_who_am_i"),
    (ENGINE,
     """        # --------------------------------
        # IDENTITY QUESTIONS ABOUT TODD
""",
     """        # --------------------------------
        # WHO AM I TO YOU (speaker relationship)
        # --------------------------------

        if (
            "who am i" in text
            or "what am i to you" in text
            or "do you know who i am" in text
            or "do you know me" in text
        ):

            return self._answer_who_am_i()

        # --------------------------------
        # IDENTITY QUESTIONS ABOUT TODD
""",
     "WHO AM I TO YOU"),
]


def fail(msg):
    print("ABORT:", msg)
    sys.exit(1)


if not os.path.exists("run_digital_todd.py"):
    fail("run from the digital-todd-genesis repo root")
if not os.path.exists("core/precision/evidence_first.py"):
    fail("patch 040 must be applied first")

pending = []
for path, old, new, marker in EDITS:
    src = open(path, encoding="utf-8").read()
    if marker in src:
        print("SKIP (already applied):", marker)
        continue
    if src.count(old) != 1:
        fail("anchor not found exactly once in %s: %r" % (path, old[:70]))
    pending.append((path, old, new))

if pending and not os.path.exists(ENGINE + ".041.bak"):
    shutil.copy2(ENGINE, ENGINE + ".041.bak")

for path, old, new in pending:
    cur = open(path, encoding="utf-8").read()
    open(path, "w", encoding="utf-8").write(cur.replace(old, new, 1))
    print("EDIT:", path)

if not (os.path.exists(TEST_FILE)
        and open(TEST_FILE, encoding="utf-8").read() == TEST_SRC):
    open(TEST_FILE, "w", encoding="utf-8").write(TEST_SRC)
    print("WRITE:", TEST_FILE)

py_compile.compile(ENGINE, doraise=True)
print("COMPILE: ok")

r = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-s", "tests",
     "-p", "test_*.py"], capture_output=True, text=True)
tail = (r.stderr or r.stdout).strip().splitlines()[-4:]
print("TESTS:", " | ".join(tail))
if r.returncode != 0:
    print("TESTS FAILED -- restore: cp %s.041.bak %s" % (ENGINE, ENGINE))
    sys.exit(2)
print("PATCH 041 OK")

#!/usr/bin/env python3
"""
Patch 039 -- make the system prompt prefix cache-stable.

Evidence (logs/model_bridge.log + llama_server.log, 2026-10-13):
  every turn re-processed ~473 prompt tokens at ~8 tok/s (~60-65 s)
  because the identity line contains "on cycle N", which changes every
  turn at token ~25, invalidating llama-server's prompt cache.

Fix (core/intelligence/model_bridge.py):
  - move the cycle number out of the front of the prompt to the very end
  - order: static identity/FACTS/RULES/voice first, then the slowly
    changing profile + journal lines, then "Cycle: N." last
  - send "cache_prompt": true explicitly

Run from repo root: python3 patch_039_prompt_cache_prefix.py
Requires patches 037+038. Idempotent; backup <file>.039.bak.
"""
import os
import py_compile
import shutil
import subprocess
import sys

TEST_FILE = "tests/test_prompt_cache_prefix.py"
TEST_SRC = '''import os
import tempfile
import unittest
from unittest import mock


class PromptCachePrefixTests(unittest.TestCase):
    def _prompt(self, cycle, is_todd=True):
        from core.intelligence import model_bridge as mbm
        line = (
            "You are Digital Todd Genesis (X), version 0.8, on cycle "
            + str(cycle) + ". Capabilities: a. Known limitations: b. "
            "Speak naturally."
        )
        tmp = tempfile.TemporaryDirectory()
        old = os.environ.get("DIGITAL_TODD_JOURNAL")
        os.environ["DIGITAL_TODD_JOURNAL"] = os.path.join(tmp.name, "j")
        try:
            with mock.patch.object(
                mbm, "identity_as_prompt_line", return_value=line
            ):
                mb = mbm.ModelBridge()
                mb.model_name = "qwen"
                mb.set_speaker("Todd" if is_todd else "Guest", is_todd)
                return mb._runtime_system_prompt()
        finally:
            if old is None:
                os.environ.pop("DIGITAL_TODD_JOURNAL", None)
            else:
                os.environ["DIGITAL_TODD_JOURNAL"] = old
            tmp.cleanup()

    def test_prefix_stable_when_cycle_changes(self):
        a = self._prompt(100)
        b = self._prompt(2999)
        common = len(os.path.commonprefix([a, b]))
        self.assertGreaterEqual(common, int(len(a) * 0.9))

    def test_cycle_kept_but_moved_to_end(self):
        a = self._prompt(100)
        self.assertNotIn("on cycle", a)
        self.assertIn("Cycle: 100.", a)
        self.assertGreater(a.index("Cycle: 100."), len(a) - 40)

    def test_guest_prompt_has_no_cycle_prefix_problem(self):
        a = self._prompt(100, is_todd=False)
        b = self._prompt(101, is_todd=False)
        common = len(os.path.commonprefix([a, b]))
        self.assertGreaterEqual(common, int(len(a) * 0.9))


if __name__ == "__main__":
    unittest.main()
'''

EDITS = [
    ("core/intelligence/model_bridge.py",
     """        identity_line = identity_as_prompt_line()
""",
     """        identity_line = identity_as_prompt_line()

        # cycle number changes every turn: keep it OUT of the prompt
        # prefix (it would invalidate llama-server's prompt cache)
        import re as _re
        cycle_line = ""
        _cm = _re.search(r", on cycle (\\d+)\\.", identity_line)
        if _cm:
            cycle_line = "Cycle: " + _cm.group(1) + "."
            identity_line = identity_line.replace(_cm.group(0), ".")
""",
     "cycle_line = \"\""),
    ("core/intelligence/model_bridge.py",
     """        return f\"\"\"{identity_line}

{speaker_line}

{profile_line}

{journal_line}

FACTS:""",
     """        return f\"\"\"{identity_line}

{speaker_line}

FACTS:""",
     "{speaker_line}\n\nFACTS:"),
    ("core/intelligence/model_bridge.py",
     """{voice_line}
\"\"\"""",
     """{voice_line}

{profile_line}

{journal_line}

{cycle_line}
\"\"\"""",
     "{cycle_line}"),
    ("core/intelligence/model_bridge.py",
     """                "n_predict": self.max_tokens,
""",
     """                "cache_prompt": True,
                "n_predict": self.max_tokens,
""",
     "\"cache_prompt\": True"),
]


def fail(msg):
    print("ABORT:", msg)
    sys.exit(1)


if not os.path.exists("run_digital_todd.py"):
    fail("run from the digital-todd-genesis repo root")
if "_log_call" not in open("core/intelligence/model_bridge.py",
                           encoding="utf-8").read():
    fail("patch 038 must be applied first")

pending = []
for path, old, new, marker in EDITS:
    src = open(path, encoding="utf-8").read()
    if marker in src:
        print("SKIP (already applied):", marker[:34].replace("\n", " "))
        continue
    if src.count(old) != 1:
        fail("anchor not found exactly once in %s: %r" % (path, old[:60]))
    pending.append((path, old, new))

for path, old, new in pending:
    cur = open(path, encoding="utf-8").read()
    bak = path + ".039.bak"
    if not os.path.exists(bak):
        shutil.copy2(path, bak)
    open(path, "w", encoding="utf-8").write(cur.replace(old, new, 1))
    print("EDIT:", path)

if not (os.path.exists(TEST_FILE)
        and open(TEST_FILE, encoding="utf-8").read() == TEST_SRC):
    open(TEST_FILE, "w", encoding="utf-8").write(TEST_SRC)
    print("WRITE:", TEST_FILE)

py_compile.compile("core/intelligence/model_bridge.py", doraise=True)
print("COMPILE: ok")

r = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-s", "tests",
     "-p", "test_*.py"], capture_output=True, text=True)
tail = (r.stderr or r.stdout).strip().splitlines()[-4:]
print("TESTS:", " | ".join(tail))
if r.returncode != 0:
    print("TESTS FAILED -- restore: for f in $(find . -name '*.039.bak');"
          " do cp \"$f\" \"${f%.039.bak}\"; done")
    sys.exit(2)
print("PATCH 039 OK")
print("Next: restart server, then say 3 different things and send:")
print("  cat logs/model_bridge.log; grep 'prompt eval' logs/llama_server.log | tail -4")

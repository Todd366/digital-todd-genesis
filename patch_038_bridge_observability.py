#!/usr/bin/env python3
"""
Patch 038 -- model bridge observability + tighter journal prompt line.

Run from the repo root:  python3 patch_038_bridge_observability.py
Requires patch 037. Idempotent; originals saved as <file>.038.bak.

model_bridge.py
  - llama-server stdout/stderr -> logs/llama_server.log (was /dev/null)
  - every generate() call appended to logs/model_bridge.log
    (time, status, seconds, prompt chars, server health)
  - timeout message now states elapsed seconds, prompt size, server health
identity_journal.py / test
  - journal prompt line 380 -> 260 chars (frees prompt budget; the
    user-content budget under -c 768 is only ~300 chars)
"""
import os
import py_compile
import shutil
import subprocess
import sys

EDITS = [
    # ---- server log instead of /dev/null ----
    ("core/intelligence/model_bridge.py",
     """            self.server_process = subprocess.Popen(
                command,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
""",
     """            _log_dir = os.path.join(
                os.path.dirname(os.path.dirname(os.path.dirname(
                    os.path.abspath(__file__)))),
                "logs",
            )
            os.makedirs(_log_dir, exist_ok=True)
            _server_log = open(
                os.path.join(_log_dir, "llama_server.log"), "ab"
            )

            self.server_process = subprocess.Popen(
                command,
                stdout=_server_log,
                stderr=_server_log,
            )
""",
     "llama_server.log"),

    # ---- _log_call method ----
    ("core/intelligence/model_bridge.py",
     """    def generate(self, prompt):
""",
     """    def _log_call(self, status, seconds, prompt_chars):
        \"\"\"Append one line per generate() call. Never raises.\"\"\"
        try:
            _dir = os.path.join(
                os.path.dirname(os.path.dirname(os.path.dirname(
                    os.path.abspath(__file__)))),
                "logs",
            )
            os.makedirs(_dir, exist_ok=True)
            with open(os.path.join(_dir, "model_bridge.log"), "a") as fh:
                fh.write(
                    time.strftime("%Y-%m-%dT%H:%M:%S")
                    + f" status={status} secs={seconds:.1f}"
                    + f" prompt_chars={prompt_chars}"
                    + f" ctx={self.context_size}"
                    + f" max_tokens={self.max_tokens}"
                    + f" threads={self.threads}"
                    + f" healthy={self._server_is_healthy()}\\n"
                )
        except Exception:
            pass

    def generate(self, prompt):
""",
     "def _log_call"),

    # ---- init timing vars before try ----
    ("core/intelligence/model_bridge.py",
     """        try:

            prompt = self._enforce_prompt_budget(prompt)
""",
     """        _t0 = time.time()
        _plen = 0

        try:

            prompt = self._enforce_prompt_budget(prompt)
""",
     "_plen = 0"),

    ("core/intelligence/model_bridge.py",
     """            with urllib.request.urlopen(
                request, timeout=self.timeout
            ) as response:
""",
     """            _plen = len(full_prompt)
            _t0 = time.time()

            with urllib.request.urlopen(
                request, timeout=self.timeout
            ) as response:
""",
     "_plen = len(full_prompt)"),

    ("core/intelligence/model_bridge.py",
     """            output = body.get("content", "").strip()
""",
     """            self._log_call("ok", time.time() - _t0, _plen)

            output = body.get("content", "").strip()
""",
     'self._log_call("ok"'),

    ("core/intelligence/model_bridge.py",
     """        except TimeoutError:

            return {
                "response":
                    "Local model inference timed out.",
""",
     """        except TimeoutError:

            _secs = time.time() - _t0
            self._log_call("timeout", _secs, _plen)

            return {
                "response":
                    f"Local model inference timed out after "
                    f"{int(_secs)}s (prompt {_plen} chars). "
                    f"Details: logs/model_bridge.log, "
                    f"logs/llama_server.log",
""",
     'self._log_call("timeout"'),

    # ---- tighter journal line ----
    ("core/identity/identity_journal.py",
     "def prompt_line(self, n: int = 3, max_chars: int = 380)",
     "def prompt_line(self, n: int = 2, max_chars: int = 260)",
     "max_chars: int = 260"),
    ("core/identity/identity_journal.py",
     "e['text'][:90]",
     "e['text'][:70]",
     "e['text'][:70]"),
    ("tests/test_speaker_auth_and_journal.py",
     "self.assertLessEqual(len(line), 380)",
     "self.assertLessEqual(len(line), 260)",
     "len(line), 260"),
]


def fail(msg):
    print("ABORT:", msg)
    sys.exit(1)


if not os.path.exists("run_digital_todd.py"):
    fail("run from the digital-todd-genesis repo root")
if not os.path.exists("core/identity/identity_journal.py"):
    fail("patch 037 must be applied first")

pending = []
for path, old, new, marker in EDITS:
    if not os.path.exists(path):
        fail("missing file " + path)
    src = open(path, encoding="utf-8").read()
    if marker in src:
        print("SKIP (already applied):", path, "|", marker[:34])
        continue
    if src.count(old) != 1:
        fail("anchor not found exactly once in %s: %r" % (path, old[:60]))
    pending.append((path, old, new))

for path, old, new in pending:
    cur = open(path, encoding="utf-8").read()
    bak = path + ".038.bak"
    if not os.path.exists(bak):
        shutil.copy2(path, bak)
    open(path, "w", encoding="utf-8").write(cur.replace(old, new, 1))
    print("EDIT:", path)

for p in sorted({e[0] for e in EDITS if e[0].endswith(".py")}):
    py_compile.compile(p, doraise=True)
print("COMPILE: ok")

r = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-s", "tests",
     "-p", "test_*.py"], capture_output=True, text=True)
tail = (r.stderr or r.stdout).strip().splitlines()[-4:]
print("TESTS:", " | ".join(tail))
if r.returncode != 0:
    print("TESTS FAILED -- restore: for f in $(find . -name '*.038.bak');"
          " do cp \"$f\" \"${f%.038.bak}\"; done")
    sys.exit(2)
print("PATCH 038 OK")
print("Next: python3 -m interfaces.cli.digital_todd  (say 'hi', then exit)")
print("Then: tail -3 logs/model_bridge.log; tail -5 logs/llama_server.log")

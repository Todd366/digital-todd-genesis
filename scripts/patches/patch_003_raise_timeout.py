"""
Patch 003 — raise model_bridge client timeout from 120s to 240s.

Two consecutive "Local model inference timed out." errors after
patch 002 could mean either (a) the ChatML formatting is somehow
slower to process, or (b) the device is just slow on cold
inference and 120s client-side timeout was already too tight --
the raw pre-patch test earlier in this session DID return, but we
don't know how long it actually took since nothing was timed.

This patch only widens the client timeout. It does not change
prompt format, stop tokens, or anything from patch 002. If
responses start working with this alone, patch 002 was fine and
120s was simply too tight. If it still times out at 240s, the
diagnostic curl command (run separately, see chat) will tell us
whether the server itself is hanging vs. genuinely just slow.

Run from repo root:
    python3 patch_003_raise_timeout.py

Idempotent: safe to re-run.
"""

import pathlib
import sys
import py_compile

TARGET = pathlib.Path("core/intelligence/model_bridge.py")

if not TARGET.exists():
    print(f"ERROR: {TARGET} not found. Run this from the repo root "
          f"(~/digital-todd-genesis).")
    sys.exit(1)

content = TARGET.read_text()

old = "        self.timeout = 120"
new = "        self.timeout = 240"

if "self.timeout = 240" in content:
    print("SKIP: timeout already raised to 240.")
elif content.count(old) == 1:
    content = content.replace(old, new, 1)
    TARGET.write_text(content)
    print("OK: timeout raised 120 -> 240 seconds.")
else:
    print("ERROR: timeout anchor not found or not unique "
          "(file may already differ). Aborting -- no changes written.")
    sys.exit(1)

try:
    py_compile.compile(str(TARGET), doraise=True)
    print("OK: model_bridge.py compiles cleanly after patch.")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR after patch:")
    print(e)
    sys.exit(1)

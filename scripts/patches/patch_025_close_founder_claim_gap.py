"""
Patch 025 -- close a real identity-boundary gap.

Live-tested: asked to "talk to the digital itself," the model
responded "I am Digital Todd Genesis, the founder and creator of
this platform." That's Todd's role, not Digital Todd's -- a
genuine identity-boundary violation. But _enforce_identity_
boundary()'s pattern list only catches the model literally saying
"I am Todd" / "my name is Todd" -- it has no check for the model
claiming Todd's specific ROLE (founder, creator, builder) in
first person without saying the name "Todd" itself. That's
exactly how this one slipped through.

Fix: add patterns for first-person claims of Todd's actual
accomplishments -- founding/creating/building BSTM, being "the
founder and creator." Same correction behavior as the existing
patterns (response discarded, honest fallback shown instead).

Run from repo root:
    python3 patch_025_close_founder_claim_gap.py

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

old = '''        _IDENTITY_VIOLATION_PATTERNS = [
            "i am todd,",
            "i am todd.",
            "i'm todd,",
            "i'm todd.",
            "as todd,",
            "my name is todd",
        ]'''

new = '''        _IDENTITY_VIOLATION_PATTERNS = [
            "i am todd,",
            "i am todd.",
            "i'm todd,",
            "i'm todd.",
            "as todd,",
            "my name is todd",
            "i am the founder",
            "i'm the founder",
            "i am the creator of bstm",
            "i'm the creator of bstm",
            "i founded bstm",
            "i created bstm",
            "i built bstm",
            "founder and creator of this platform",
        ]'''

if "founder and creator of this platform" in content:
    print("SKIP: founder-claim patterns already present.")
elif content.count(old) == 1:
    content = content.replace(old, new, 1)
    TARGET.write_text(content)
    print("OK: added Todd's-role-claim patterns to identity "
          "boundary guard.")
else:
    print("ERROR: pattern-list anchor not found or not unique "
          "(file may already differ). Aborting -- no changes written.")
    sys.exit(1)

try:
    py_compile.compile(str(TARGET), doraise=True)
    print("OK: model_bridge.py compiles cleanly after patch.")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR after patch:")
    print(e)
    sys.exit(1)

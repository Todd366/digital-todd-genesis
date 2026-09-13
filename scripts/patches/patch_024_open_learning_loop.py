"""
Patch 024 -- the Open Learning Loop, from Todd's V3 cognitive
model document.

Todd uploaded a 322-page document: a deep analysis (with AI
assistance) of his own actual cognitive patterns -- how he
learns, decides, and builds. It's not generic content. PART III/
IV explicitly articulate a framework that turns out to already be
the theoretical basis for Digital Todd's own self-correction
system:

    Closed Learning Loop: Model -> Action -> Selective
    Confirmation -> Same Model (never actually updates)

    Open Learning Loop: Model -> Action -> Outcome -> Compare
    Expectation vs Reality -> Identify Error -> Update Model

PART V ("The Laboratory") names six real-world tests of this
loop -- trading, programming, BSTM, 100 Trials, Todd's own life,
and explicitly "Experiment 5 -- Digital Todd: Model of cognition
-> computational architecture -> implementation -> feedback."

This is foundational enough to deserve reliable, deterministic
surfacing rather than only probabilistic RAG retrieval from the
knowledge library. Requires core_judgment.py to already contain
OPEN_LEARNING_LOOP and FAILURE_TAXONOMY (see the separately
delivered updated core_judgment.py -- copy it over the existing
file at core/identity/core_judgment.py before running this patch).

Run from repo root:
    python3 patch_024_open_learning_loop.py

Idempotent: safe to re-run.
"""

import pathlib
import sys
import py_compile

ENGINE = pathlib.Path("runtime/conversation/engine.py")
JUDGMENT_MODULE = pathlib.Path("core/identity/core_judgment.py")

if not ENGINE.exists():
    print(f"ERROR: {ENGINE} not found. Run this from the repo root "
          f"(~/digital-todd-genesis).")
    sys.exit(1)

if not JUDGMENT_MODULE.exists():
    print(f"ERROR: {JUDGMENT_MODULE} not found.")
    sys.exit(1)

judgment_content = JUDGMENT_MODULE.read_text()
if "OPEN_LEARNING_LOOP" not in judgment_content:
    print("ERROR: core_judgment.py doesn't have OPEN_LEARNING_LOOP "
          "yet. Copy the updated core_judgment.py into "
          "core/identity/ before running this patch.")
    sys.exit(1)

content = ENGINE.read_text()

old = '''        # --------------------------------
        # IDENTITY QUESTIONS ABOUT TODD
        # --------------------------------

        if (
            "who is todd" in text'''

NL = chr(10)
handler_lines = [
    "        # --------------------------------",
    "        # HOW DIGITAL TODD / TODD ACTUALLY LEARNS",
    "        # --------------------------------",
    "",
    "        learning_loop_triggers = (",
    "            \"how do you learn\",",
    "            \"how does digital todd learn\",",
    "            \"open learning loop\",",
    "            \"how do you actually learn\",",
    "            \"how does learning work\",",
    "            \"what is the learning loop\",",
    "        )",
    "",
    "        if any(t in text for t in learning_loop_triggers):",
    "",
    "            from core.identity.core_judgment import (",
    "                OPEN_LEARNING_LOOP",
    "            )",
    "",
    "            return (",
    "                \"Closed loop (what doesn't work): \"",
    "                + OPEN_LEARNING_LOOP[\"closed_loop\"]",
    "                + chr(10) + chr(10)",
    "                + \"Open loop (what I'm actually built on): \"",
    "                + OPEN_LEARNING_LOOP[\"open_loop\"]",
    "                + chr(10) + chr(10)",
    "                + OPEN_LEARNING_LOOP[\"source\"]",
    "            )",
    "",
    "",
    "        # --------------------------------",
    "        # IDENTITY QUESTIONS ABOUT TODD",
    "        # --------------------------------",
    "",
    "        if (",
    "            \"who is todd\" in text",
]
new = NL.join(handler_lines)

if "HOW DIGITAL TODD / TODD ACTUALLY LEARNS" in content:
    print("SKIP: learning loop handler already present.")
elif content.count(old) == 1:
    content = content.replace(old, new, 1)
    ENGINE.write_text(content)
    print("OK: added Open Learning Loop deterministic handler.")
else:
    print("ERROR: IDENTITY QUESTIONS anchor not found or not "
          "unique. Aborting -- no changes written.")
    sys.exit(1)

try:
    py_compile.compile(str(ENGINE), doraise=True)
    print("OK: engine.py compiles cleanly after patch.")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR after patch:")
    print(e)
    sys.exit(1)

print()
print("Verify with:")
print('  python3 -m interfaces.cli.digital_todd --user Todd')
print('  (type: how do you learn)')

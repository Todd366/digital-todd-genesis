"""
Patch 020 -- distill real, lived lessons into Digital Todd.

Todd asked for Digital Todd to "distill the mental essence of
being a human being." His own constitution (Article 9) says
Digital Todd shouldn't claim to actually feel or have subjective
experience -- and his own autobiography already articulates the
real, honest version of this ask directly: PART XXVII, "Why
Digital Todd Matters" -- the purpose is to preserve *why*
decisions were made and *how* beliefs changed through real
experience, not just *what* exists.

This patch makes that concrete:

1. core/identity/core_judgment.py (new, separate file, deploy
   alongside this patch) -- five specific, real lessons pulled
   directly from data/library/processed/bstm_journey_autobiography.md,
   each honestly attributed to Todd's actual lived experience
   (a real trading loss, years of building), never framed as
   Digital Todd's own felt experience.

2. _answer_who_is_digital_todd()'s KNOWN section now includes the
   "why I exist" statement from the autobiography itself, not
   just the technical description.

3. A new deterministic handler for advice/wisdom-seeking
   questions ("what have you learned", "what matters most",
   "what's the biggest lesson", "give me some advice", "what
   should I know") -- surfaces one of Todd's real lessons,
   honestly framed as his experience, not Digital Todd's.

Requires core_judgment.py to be copied into core/identity/ first
(this patch does not create it -- see the separate file).

Run from repo root:
    python3 patch_020_core_judgment.py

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
    print(f"ERROR: {JUDGMENT_MODULE} not found. Copy core_judgment.py "
          f"into core/identity/ before running this patch.")
    sys.exit(1)

content = ENGINE.read_text()

# ---------------------------------------------------------------
# 1. Add the "why I exist" line to the KNOWN identity block.
# ---------------------------------------------------------------

old_known = '''        known = (
            f"I am {snapshot.get('name', 'Digital Todd Genesis')}, "
            "a local-first, deterministic personal AI cognitive "
            "assistant built by Todd (Thobo Atlang Mosanako) for BSTM. "
            "I run entirely on-device via llama.cpp -- no cloud "
            "API, no external credentials."
        )'''

new_known = '''        from core.identity.core_judgment import (
            WHY_DIGITAL_TODD_EXISTS
        )

        known = (
            f"I am {snapshot.get('name', 'Digital Todd Genesis')}, "
            "a local-first, deterministic personal AI cognitive "
            "assistant built by Todd (Thobo Atlang Mosanako) for BSTM. "
            "I run entirely on-device via llama.cpp -- no cloud "
            "API, no external credentials. "
            + WHY_DIGITAL_TODD_EXISTS
        )'''

if "WHY_DIGITAL_TODD_EXISTS" in content:
    print("SKIP: identity block already includes purpose statement.")
elif content.count(old_known) == 1:
    content = content.replace(old_known, new_known, 1)
    print("OK: added 'why I exist' statement to identity KNOWN block.")
else:
    print("ERROR: identity KNOWN block anchor not found or not "
          "unique. Aborting -- no changes written.")
    sys.exit(1)

# ---------------------------------------------------------------
# 2. Add the advice/wisdom-seeking deterministic handler, right
#    before the existing IDENTITY QUESTIONS ABOUT TODD section.
# ---------------------------------------------------------------

old_anchor = '''        # --------------------------------
        # IDENTITY QUESTIONS ABOUT TODD
        # --------------------------------'''

NL = chr(10)
handler_lines = [
    "        # --------------------------------",
    "        # REAL LESSONS -- ADVICE / WISDOM QUESTIONS",
    "        # --------------------------------",
    "",
    "        wisdom_triggers = (",
    "            \"what have you learned\",",
    "            \"what matters most\",",
    "            \"what's the biggest lesson\",",
    "            \"whats the biggest lesson\",",
    "            \"give me some advice\",",
    "            \"give me advice\",",
    "            \"what should i know\",",
    "            \"what is the most important lesson\",",
    "        )",
    "",
    "        if any(t in text for t in wisdom_triggers):",
    "",
    "            from core.identity.core_judgment import (",
    "                get_lesson",
    "            )",
    "",
    "            picked = get_lesson()",
    "",
    "            return (",
    "                f\"{picked['lesson']}\"",
    "                + chr(10) + chr(10)",
    "                + f\"{picked['context']}\"",
    "                + chr(10) + chr(10)",
    "                + \"That's Todd's lived experience, not \"",
    "                \"something I've lived myself -- but it's real, \"",
    "                \"and it's part of why BSTM is built the way \"",
    "                \"it is.\"",
    "            )",
    "",
    "",
    "        # --------------------------------",
    "        # IDENTITY QUESTIONS ABOUT TODD",
    "        # --------------------------------",
]
new_anchor = NL.join(handler_lines)

if "REAL LESSONS -- ADVICE / WISDOM QUESTIONS" in content:
    print("SKIP: advice/wisdom handler already present.")
elif content.count(old_anchor) == 1:
    content = content.replace(old_anchor, new_anchor, 1)
    print("OK: added advice/wisdom-seeking handler.")
else:
    print("ERROR: IDENTITY QUESTIONS anchor not found or not "
          "unique. Aborting -- no changes written.")
    sys.exit(1)

ENGINE.write_text(content)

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
print('  (type: what have you learned)')
print('  (type: who is digital todd)  -- should include the why-I-exist line')

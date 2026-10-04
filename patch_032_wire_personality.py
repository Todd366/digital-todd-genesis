"""
Patch 032 -- give Digital Todd an actual voice, not just facts.

Direct answer to "why doesn't it have personality/humor/character
like Claude": partly a hardware ceiling (a 1.5B local model will
never match a frontier model's range), but the bigger, fixable
part is that the system prompt never told the model WHO to sound
like -- only WHAT it knows (identity facts) and WHAT NOT to claim
(rules). A small instruct model given a clear, specific voice to
inhabit performs that voice far more consistently than one just
told to "answer directly."

Requires core/identity/personality.py to exist first (see the
separately delivered file -- copy it into core/identity/ before
running this patch).

Kept deliberately short (67 tokens measured) to preserve the
~170-token safety margin established in patches 012-015 -- this
isn't free, and blowing that budget back open would reintroduce
the exact context-overflow bug fixed earlier today.

Run from repo root:
    python3 patch_032_wire_personality.py

Idempotent: safe to re-run.
"""

import pathlib
import sys
import py_compile

TARGET = pathlib.Path("core/intelligence/model_bridge.py")
PERSONALITY_MODULE = pathlib.Path("core/identity/personality.py")

if not TARGET.exists():
    print(f"ERROR: {TARGET} not found. Run this from the repo root "
          f"(~/digital-todd-genesis).")
    sys.exit(1)

if not PERSONALITY_MODULE.exists():
    print(f"ERROR: {PERSONALITY_MODULE} not found. Copy "
          f"personality.py into core/identity/ before running "
          f"this patch.")
    sys.exit(1)

content = TARGET.read_text()

old = '''RULES: Answer directly, don't quote these instructions. Distinguish known facts from inference; say so if info is unavailable. Never claim sentience, consciousness, or feelings -- including in creative writing about yourself.
"""'''

new = '''RULES: Answer directly, don't quote these instructions. Distinguish known facts from inference; say so if info is unavailable. Never claim sentience, consciousness, or feelings -- including in creative writing about yourself.

{voice_line}
"""'''

if "{voice_line}" in content:
    print("SKIP: voice already wired into system prompt.")
elif content.count(old) == 1:
    content = content.replace(old, new, 1)
    print("OK: added voice_line placeholder to system prompt "
          "template.")
else:
    print("ERROR: RULES anchor not found or not unique -- the "
          "file may not match the expected patch-012 baseline. "
          "Aborting -- no changes written.")
    sys.exit(1)

# Add the import + voice_line computation right before the
# f-string return statement.
old_return_start = '''        return f"""{identity_line}'''

new_return_start = '''        from core.identity.personality import VOICE
        voice_line = VOICE

        return f"""{identity_line}'''

if "from core.identity.personality import VOICE" in content:
    print("SKIP: personality import already present.")
elif content.count(old_return_start) == 1:
    content = content.replace(old_return_start, new_return_start, 1)
    print("OK: wired VOICE import into _runtime_system_prompt().")
else:
    print("ERROR: return-statement anchor not found or not "
          "unique. Aborting -- no changes written.")
    sys.exit(1)

TARGET.write_text(content)

try:
    py_compile.compile(str(TARGET), doraise=True)
    print("OK: model_bridge.py compiles cleanly after patch.")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR after patch:")
    print(e)
    sys.exit(1)

print()
print("Verify with:")
print('  python3 -m interfaces.cli.digital_todd --user Todd')
print('  (type: hi, then ask it something opinion-based)')
print('  -> should sound more direct/characterful, less flat-assistant')

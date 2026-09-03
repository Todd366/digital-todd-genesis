"""
Patch 007 -- live identity-growth write path.

Gap found on audit: core/identity/todd_profile.py has
record_idea() and record_self_created_skill() methods, and
as_prompt_line() already surfaces them into the system prompt --
but NEITHER method is ever called from runtime/conversation/
engine.py. ideas.jsonl has no write path from conversation at
all. self_created_skills.jsonl only grows when a developer
manually logs a skill (per its own docstring). Net effect: Todd
can't say "remember that X" and have it actually persist and grow
Digital Todd's identity. The infrastructure existed; the trigger
that uses it didn't.

Fix: a "remember that / remember this / note that" trigger in
answer(), gated to Todd only (mirrors patches 001/006 -- identity
writes are Todd-only, same as trading detail is Todd-only). Calls
profile.record_idea() with the stated fact, then confirms back
with a running count so growth is visible in the conversation
itself, not just in the file.

This does not touch trading, greeting, or any other branch.

Run from repo root:
    python3 patch_007_identity_growth_writepath.py

Idempotent: safe to re-run.
"""

import pathlib
import sys
import py_compile

TARGET = pathlib.Path("runtime/conversation/engine.py")

if not TARGET.exists():
    print(f"ERROR: {TARGET} not found. Run this from the repo root "
          f"(~/digital-todd-genesis).")
    sys.exit(1)

content = TARGET.read_text()

if "_speaker_is_todd" not in content:
    print("ERROR: _speaker_is_todd() helper not found. "
          "Run patch_001_speaker_aware_fastpath.py first.")
    sys.exit(1)

old = '''        text = message.lower().strip()

        # --------------------------------
        # LIVE GOLD TRADING REQUESTS
        # --------------------------------'''

new = '''        text = message.lower().strip()

        # --------------------------------
        # IDENTITY GROWTH -- LIVE WRITE PATH
        # --------------------------------

        remember_triggers = (
            "remember that ",
            "remember this: ",
            "remember this -- ",
            "note that ",
            "please remember that ",
        )

        for trigger in remember_triggers:

            if text.startswith(trigger):

                if not self._speaker_is_todd():

                    return (
                        "Only Todd can teach me new things about "
                        "myself or add to what I remember long "
                        "term -- that keeps my self-model "
                        "trustworthy. I can still chat with you "
                        "normally."
                    )

                fact = message[len(trigger):].strip()

                if not fact:

                    return (
                        "I didn't catch what to remember -- "
                        "say it again after \\"remember that\\"."
                    )

                from core.identity.todd_profile import (
                    ToddProfile
                )

                profile = ToddProfile()
                profile.record_idea(fact, tag="remembered_fact")

                total = len(profile.recent_ideas(limit=10000))

                return (
                    f"Noted -- that's now part of what I "
                    f"actually remember, not just something "
                    f"logged in passing. I have {total} "
                    f"remembered items on record now."
                )

        # --------------------------------
        # LIVE GOLD TRADING REQUESTS
        # --------------------------------'''

if "IDENTITY GROWTH -- LIVE WRITE PATH" in content:
    print("SKIP: identity growth write path already present.")
elif content.count(old) == 1:
    content = content.replace(old, new, 1)
    TARGET.write_text(content)
    print("OK: added 'remember that' identity-growth write path.")
else:
    print("ERROR: insertion anchor not found or not unique "
          "(file may already differ). Aborting -- no changes written.")
    sys.exit(1)

try:
    py_compile.compile(str(TARGET), doraise=True)
    print("OK: engine.py compiles cleanly after patch.")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR after patch:")
    print(e)
    sys.exit(1)

print()
print("Verify with:")
print('  python3 -m interfaces.cli.digital_todd --user Todd')
print('  (type: remember that I prefer surgical patches over rewrites)')
print('  (type: remember that I prefer surgical patches over rewrites)')
print('  -> count should go up by 1 each time')
print('  python3 -m interfaces.cli.digital_todd --user Guest')
print('  (type: remember that I am the CEO)')
print('  -> should be refused, nothing written')

"""
Patch 001 — speaker-aware deterministic fast-path answers.

Bug: runtime/conversation/engine.py answer() has a hardcoded
"Hello Todd." greeting fast-path that fires for ANY speaker,
ignoring self.model_bridge.speaker.is_todd. SpeakerContext is
wired correctly into the LLM system prompt (model_bridge path),
but this deterministic zero-LLM fast-path bypasses it entirely.
Net effect: a non-Todd speaker saying "hi" gets called Todd.

Fix: greeting fast-path now checks speaker identity and responds
accordingly. Also adds a reusable self._speaker_is_todd() / 
self._speaker_name() helper pair on ConversationEngine so future
deterministic handlers can stay speaker-aware without re-deriving
this each time.

Run from repo root:
    python3 patch_001_speaker_aware_fastpath.py

Idempotent: safe to re-run, it checks before patching.
"""

import pathlib
import sys

TARGET = pathlib.Path("runtime/conversation/engine.py")

if not TARGET.exists():
    print(f"ERROR: {TARGET} not found. Run this from the repo root "
          f"(~/digital-todd-genesis).")
    sys.exit(1)

content = TARGET.read_text()

# ---------------------------------------------------------------
# 1. Add speaker helper methods right after __init__ (anchored on
#    the end of remember_conversation, which always follows
#    __init__ in this file).
# ---------------------------------------------------------------

helper_anchor = '''    def remember_conversation(
        self,
        message: str
    ):

        self.history.append(message)

        if len(self.history) > 20:

            self.history = self.history[-20:]
'''

helper_insert = helper_anchor + '''
    def _speaker_is_todd(self) -> bool:
        return bool(
            getattr(
                self.model_bridge.speaker,
                "is_todd",
                True,
            )
        )

    def _speaker_name(self) -> str:
        return getattr(
            self.model_bridge.speaker,
            "name",
            "Todd",
        ) or "Todd"
'''

if "_speaker_is_todd" in content:
    print("SKIP: speaker helper methods already present.")
else:
    if content.count(helper_anchor) != 1:
        print("ERROR: helper anchor not found or not unique. "
              "File may have already been edited. Aborting patch 1a.")
        sys.exit(1)
    content = content.replace(helper_anchor, helper_insert, 1)
    print("OK: inserted _speaker_is_todd / _speaker_name helpers.")

# ---------------------------------------------------------------
# 2. Fix the hardcoded "Hello Todd." greeting fast-path.
# ---------------------------------------------------------------

greeting_old = '''        if text in {
            "hi",
            "hello",
            "hey",
            "hey digital todd",
            "hello digital todd",
        }:

            return (
                "Hello Todd. "
                "I'm here. "
                "What would you like to explore?"
            )'''

greeting_new = '''        if text in {
            "hi",
            "hello",
            "hey",
            "hey digital todd",
            "hello digital todd",
        }:

            if self._speaker_is_todd():
                return (
                    "Hello Todd. "
                    "I'm here. "
                    "What would you like to explore?"
                )

            return (
                f"Hello {self._speaker_name()}. "
                "I'm Digital Todd -- built by Todd, "
                "not by an AI company. "
                "I don't have shared history with you "
                "the way I do with him. "
                "What can I help you with?"
            )'''

if 'if self._speaker_is_todd():' in content and 'Hello {self._speaker_name()}' in content:
    print("SKIP: greeting fast-path already speaker-aware.")
else:
    if content.count(greeting_old) != 1:
        print("ERROR: greeting anchor not found or not unique. "
              "File may already differ from expected baseline. "
              "Aborting patch 1b -- no changes written.")
        sys.exit(1)
    content = content.replace(greeting_old, greeting_new, 1)
    print("OK: patched greeting fast-path to be speaker-aware.")

TARGET.write_text(content)

# ---------------------------------------------------------------
# 3. Compile check.
# ---------------------------------------------------------------

import py_compile
try:
    py_compile.compile(str(TARGET), doraise=True)
    print("OK: engine.py compiles cleanly after patch.")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR after patch:")
    print(e)
    sys.exit(1)

print()
print("DONE. Verify with:")
print('  python3 -m interfaces.cli.digital_todd --user Guest')
print('  (type: hi)   -> should NOT call the guest "Todd"')
print('  python3 -m interfaces.cli.digital_todd --user Todd')
print('  (type: hi)   -> should greet as Todd, unchanged')

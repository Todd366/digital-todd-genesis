"""
Patch 028 -- fix a real gap in patches 026/027: conversation
turns only got recorded when a message reached
cognitive_response() (the LLM path). Live-tested: "what have you
learned so far" hit the curated-lesson deterministic handler,
which returns directly from answer() WITHOUT ever calling
cognitive_response() -- so remember_turn() never fired. The very
next message, "so what does that mean," had genuinely empty
conversation_turns and correctly (from the model's point of view)
said it had no context. The infrastructure worked; it just wasn't
wired to catch every exit path.

Fix: rename the current answer() body to _answer_impl(), and add
a thin answer() wrapper that calls it, records the turn
universally (whichever path produced the response -- deterministic
handler or full cognitive_response()), and returns. Removes the
now-redundant remember_turn() call inside cognitive_response()
itself to avoid double-recording the same turn.

Run from repo root:
    python3 patch_028_universal_turn_recording.py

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

if "def remember_turn" not in content:
    print("ERROR: patch 026 not found. Run patch_026 and patch_027 "
          "first.")
    sys.exit(1)

# ---------------------------------------------------------------
# 1. Remove the now-redundant remember_turn() call inside
#    cognitive_response() -- the new answer() wrapper will handle
#    every path, including this one.
# ---------------------------------------------------------------

old_inner = '''        final_response = formatted.get(
            "message",
            response
        )

        self.remember_turn(message, final_response)

        return final_response'''

new_inner = '''        final_response = formatted.get(
            "message",
            response
        )

        return final_response'''

if content.count(old_inner) == 1:
    content = content.replace(old_inner, new_inner, 1)
    print("OK: removed redundant remember_turn() call from "
          "cognitive_response().")
elif "self.remember_turn(message, final_response)" not in content:
    print("SKIP: cognitive_response() already has no direct "
          "remember_turn() call.")
else:
    print("ERROR: inner remember_turn anchor not found or not "
          "unique. Aborting -- no changes written.")
    sys.exit(1)

# ---------------------------------------------------------------
# 2. Rename answer() -> _answer_impl(), add a universal wrapper.
# ---------------------------------------------------------------

old_def = '''    def answer(
        self,
        message: str
    ):

        self.remember_conversation(
            message
        )

        text = message.lower().strip()'''

NL = chr(10)
new_def_lines = [
    "    def answer(",
    "        self,",
    "        message: str",
    "    ):",
    "",
    "        response = self._answer_impl(message)",
    "",
    "        self.remember_turn(message, response)",
    "",
    "        return response",
    "",
    "    def _answer_impl(",
    "        self,",
    "        message: str",
    "    ):",
    "",
    "        self.remember_conversation(",
    "            message",
    "        )",
    "",
    "        text = message.lower().strip()",
]
new_def = NL.join(new_def_lines)

if "def _answer_impl" in content:
    print("SKIP: answer() wrapper already present.")
elif content.count(old_def) == 1:
    content = content.replace(old_def, new_def, 1)
    print("OK: wrapped answer() to universally record every turn.")
else:
    print("ERROR: answer() definition anchor not found or not "
          "unique. Aborting -- no changes written.")
    sys.exit(1)

TARGET.write_text(content)

try:
    py_compile.compile(str(TARGET), doraise=True)
    print("OK: engine.py compiles cleanly after patch.")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR after patch:")
    print(e)
    sys.exit(1)

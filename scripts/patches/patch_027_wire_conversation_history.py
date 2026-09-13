"""
Patch 027 -- actually inject conversation history into the prompt.

Patch 026 built the tracking infrastructure (remember_turn(),
recent_conversation_text()) but didn't wire it into
build_model_prompt() yet -- this closes that gap. Without this,
the tracking exists but the model still never sees it.

Requires patch 026 to be applied first.

Adds a compact "RECENT CONVERSATION" section (last 3 turns,
each side capped short by recent_conversation_text() itself)
right after the USER MESSAGE line, so the model has actual
context for follow-ups like "so what does that mean" instead of
treating every message as the start of a new conversation.

Token cost is small and bounded (patch 015's truncation backstop
still protects against overflow regardless of what's added here).

Run from repo root:
    python3 patch_027_wire_conversation_history.py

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
    print("ERROR: patch 026 (remember_turn / recent_conversation_text) "
          "not found. Run patch_026_conversation_continuity.py first.")
    sys.exit(1)

old = '''        return (
            (packet_text if intent == "trading_intelligence" else "") +
            "You are Digital Todd Genesis.\\n\\n"
            "Process the user's message using the "
            "available cognitive trace.\\n\\n"
            f"USER MESSAGE:\\n{message}\\n\\n"
            f"INTENT:\\n{intent}\\n\\n"'''

new = '''        recent_conv = self.recent_conversation_text(limit=3)
        recent_conv_block = (
            f"RECENT CONVERSATION:\\n{recent_conv}\\n\\n"
            if recent_conv else ""
        )

        return (
            (packet_text if intent == "trading_intelligence" else "") +
            "You are Digital Todd Genesis.\\n\\n"
            "Process the user's message using the "
            "available cognitive trace.\\n\\n"
            + recent_conv_block +
            f"USER MESSAGE:\\n{message}\\n\\n"
            f"INTENT:\\n{intent}\\n\\n"'''

if "RECENT CONVERSATION:" in content:
    print("SKIP: conversation history already wired into prompt.")
elif content.count(old) == 1:
    content = content.replace(old, new, 1)
    TARGET.write_text(content)
    print("OK: wired recent conversation history into build_model_prompt().")
else:
    print("ERROR: prompt-return anchor not found or not unique "
          "(file may already differ). Aborting -- no changes written.")
    sys.exit(1)

try:
    py_compile.compile(str(TARGET), doraise=True)
    print("OK: engine.py compiles cleanly after patch.")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR after patch:")
    print(e)
    sys.exit(1)

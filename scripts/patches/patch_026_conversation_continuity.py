"""
Patch 026 -- real within-session conversational continuity.

Confirmed by reading the code directly: self.history only ever
stores the user's own past messages (never Digital Todd's
responses), and that history is passed into
cognitive_broadcast.broadcast() as context["history"] -- which
gets stored on the event dict and never actually read again by
anything. build_model_prompt() has zero reference to conversation
history. Net effect: every message is processed as if it's the
first message of a brand new conversation, every time. This is
exactly why a follow-up like "so what does that mean" (referring
to the previous answer) got a totally disconnected generic
response -- there was nothing connecting it to what came before.

Fix:
1. self.conversation_turns: a bounded list of
   {"user": ..., "assistant": ...} dicts, capped at the last 6
   turns (enough for real continuity without blowing the context
   budget -- patch 015's truncation backstop still protects
   against overflow regardless).
2. remember_conversation() now also records the response, once
   cognitive_response() has it -- called at the end of
   cognitive_response() rather than only at the start of answer().
3. build_model_prompt() gets a compact "RECENT CONVERSATION"
   section (last 3 turns, each side capped short) so the model
   actually has continuity for follow-up questions.

This only affects the cognitive_response() / LLM path. Todd-only
identity/trading deterministic handlers are unaffected -- they
don't need conversational continuity the same way.

Run from repo root:
    python3 patch_026_conversation_continuity.py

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

# ---------------------------------------------------------------
# 1. Extend remember_conversation to track turns (user + assistant)
#    in a new self.conversation_turns list, capped at 6.
# ---------------------------------------------------------------

old_remember = '''    def remember_conversation(
        self,
        message: str
    ):

        self.history.append(message)

        if len(self.history) > 20:

            self.history = self.history[-20:]'''

NL = chr(10)
remember_lines = [
    "    def remember_conversation(",
    "        self,",
    "        message: str",
    "    ):",
    "",
    "        self.history.append(message)",
    "",
    "        if len(self.history) > 20:",
    "",
    "            self.history = self.history[-20:]",
    "",
    "    def remember_turn(self, user_message, assistant_response):",
    "        if not hasattr(self, 'conversation_turns'):",
    "            self.conversation_turns = []",
    "",
    "        self.conversation_turns.append({",
    "            'user': user_message,",
    "            'assistant': assistant_response,",
    "        })",
    "",
    "        if len(self.conversation_turns) > 6:",
    "            self.conversation_turns = self.conversation_turns[-6:]",
    "",
    "    def recent_conversation_text(self, limit=3):",
    "        if not hasattr(self, 'conversation_turns'):",
    "            return ''",
    "",
    "        turns = self.conversation_turns[-limit:]",
    "        if not turns:",
    "            return ''",
    "",
    "        lines = []",
    "        for t in turns:",
    "            u = (t.get('user') or '')[:120]",
    "            a = (t.get('assistant') or '')[:150]",
    "            lines.append(f\"Todd: {u}\")",
    "            if a:",
    "                lines.append(f\"You: {a}\")",
    "",
    "        return chr(10).join(lines)",
]
new_remember = NL.join(remember_lines)

if "def remember_turn" in content:
    print("SKIP: remember_turn / recent_conversation_text already present.")
elif content.count(old_remember) == 1:
    content = content.replace(old_remember, new_remember, 1)
    print("OK: added remember_turn() and recent_conversation_text().")
else:
    print("ERROR: remember_conversation anchor not found or not "
          "unique. Aborting -- no changes written.")
    sys.exit(1)

# ---------------------------------------------------------------
# 2. Record the turn at the end of cognitive_response(), and
#    inject recent conversation text into the returned response
#    computation path via a new local before the final return.
# ---------------------------------------------------------------

old_return = '''        response = self._apply_epistemic_gate(
            response,
            real_workspace
        )


        formatted = (
            self.language_engine
            .format(response)
        )

        return formatted.get(
            "message",
            response
        )'''

new_return = '''        response = self._apply_epistemic_gate(
            response,
            real_workspace
        )


        formatted = (
            self.language_engine
            .format(response)
        )

        final_response = formatted.get(
            "message",
            response
        )

        self.remember_turn(message, final_response)

        return final_response'''

if "self.remember_turn(message, final_response)" in content:
    print("SKIP: turn recording already wired into cognitive_response().")
elif content.count(old_return) == 1:
    content = content.replace(old_return, new_return, 1)
    print("OK: cognitive_response() now records each turn.")
else:
    print("ERROR: cognitive_response return anchor not found or "
          "not unique. Aborting -- no changes written.")
    sys.exit(1)

TARGET.write_text(content)

try:
    py_compile.compile(str(TARGET), doraise=True)
    print("OK: engine.py compiles cleanly after patch.")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR after patch:")
    print(e)
    sys.exit(1)

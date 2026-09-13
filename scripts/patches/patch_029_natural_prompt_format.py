"""
Patch 029 -- the real answer to "why doesn't Digital Todd feel
like talking to Claude/GPT/Grok."

Found a concrete, fixable cause: build_model_prompt() fed the
1.5B model raw Python data structures as if they were natural
language. evidence_text and entity_names are Python LISTS, but
the prompt did f"EVIDENCE:\\n{evidence_text}\\n\\n" -- which
prints the literal list repr: ['item one', 'item two'], brackets,
quotes, commas and all. Then it wrapped everything in bureaucratic
field labels: INTENT / CONCEPTS / ENTITIES / EVIDENCE / COGNITIVE
CONFIDENCE / COGNITIVE UNCERTAINTY. A small instruct model given a
prompt that looks like a data-processing report tends to mimic
that register back -- "I have processed your message and
identified 0 entities and 1 concepts" is a direct symptom of this,
not a capability ceiling.

Fix: same underlying information (evidence, recent conversation,
the actual message), restructured as natural prose in a
Todd/You conversational turn format -- much closer to how
Claude/GPT-style chat prompts are actually built. Evidence is
now real bullet-point background text, only included when
present, framed as "don't just recite this" so it grounds instead
of gets parroted. INTENT/CONCEPTS/COGNITIVE CONFIDENCE labels are
dropped from what the model sees entirely (they're not useful raw
data for natural conversation) -- concepts/intent are still
computed upstream for internal tracking, just no longer shoved
into the LLM-facing prompt as field labels.

This does not change context budget math meaningfully (roughly
the same content, restructured) -- patch 015's truncation
backstop still applies regardless.

Run from repo root:
    python3 patch_029_natural_prompt_format.py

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

old = '''        recent_conv = self.recent_conversation_text(limit=3)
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
            f"INTENT:\\n{intent}\\n\\n"
            f"CONCEPTS:\\n{concepts}\\n\\n"
            f"ENTITIES:\\n{entity_names}\\n\\n"
            f"EVIDENCE:\\n{evidence_text}\\n\\n"
            f"COGNITIVE CONFIDENCE:\\n{confidence}\\n\\n"
            f"COGNITIVE UNCERTAINTY:\\n{uncertainty}\\n\\n"
            "Use the evidence provided. "
            "Do not invent unsupported facts. "
            "Distinguish known information from inference. "
            "If evidence is insufficient, state that clearly."
        )'''

NL = chr(10)
new_lines = [
    "        recent_conv = self.recent_conversation_text(limit=3)",
    "        recent_conv_block = (",
    "            f\"{recent_conv}{chr(10)}{chr(10)}\"",
    "            if recent_conv else \"\"",
    "        )",
    "",
    "        background_lines = [e for e in evidence_text if e]",
    "        background_block = \"\"",
    "        if background_lines:",
    "            bullets = chr(10).join(",
    "                f\"- {b}\" for b in background_lines[:5]",
    "            )",
    "            background_block = (",
    "                \"Some background that might be relevant \"",
    "                \"(use it only if it actually helps -- don't \"",
    "                \"just repeat it back):\"",
    "                + chr(10) + bullets + chr(10) + chr(10)",
    "            )",
    "",
    "        return (",
    "            (packet_text if intent == \"trading_intelligence\" else \"\") +",
    "            \"You're Digital Todd, having a real conversation \"",
    "            \"with Todd. Talk like a thoughtful person would -- \"",
    "            \"direct, warm, no meta-commentary about processing \"",
    "            \"messages or detecting intent. Just answer.\"",
    "            + chr(10) + chr(10)",
    "            + recent_conv_block",
    "            + background_block",
    "            + f\"Todd: {message}\"",
    "            + chr(10) + \"You:\"",
    "        )",
]
new = NL.join(new_lines)

if "having a real conversation" in content:
    print("SKIP: prompt already restructured to natural format.")
elif content.count(old) == 1:
    content = content.replace(old, new, 1)
    TARGET.write_text(content)
    print("OK: rewrote build_model_prompt() to natural "
          "conversational format.")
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

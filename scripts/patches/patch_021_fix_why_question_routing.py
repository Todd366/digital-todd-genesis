"""
Patch 021 -- same bug class as patch 019, different trigger.

text.startswith("why") catches an enormous, completely ordinary
class of questions ("why?", "why not", "why is that so", "why is
the sky blue" -- anything). When there's no matching reasoning
state, it fell through to a "Relevant memory:" dump of raw ledger
entry.content -- which, per patch 019's root-cause finding, is the
ORCHESTRATOR'S OWN past canned template output, not real
knowledge or the actual past user message. Live-tested: this
produced things like "todd is tsotso" and repeated generic
cognitive-cycle boilerplate presented as if it were a reasoned
answer to "why?".

Fix: keep the states-based branch (genuinely useful structured
epistemic humility when a real reasoning state exists). Remove
the memories-dump fallback entirely -- when there's no reasoning
state, "why" questions now fall through to cognitive_response(),
same as "tell me about" does after patch 019. That's where the
real model + knowledge-library RAG path lives, which is where an
open-ended "why" question belongs.

Run from repo root:
    python3 patch_021_fix_why_question_routing.py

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

old = '''        if text.startswith("why"):

            memories = self.search_memory(
                message
            )

            states = self.search_states(
                message
            )

            if states:

                state = states[0]

                return (
                    f"My current understanding is:\\n\\n"
                    f"{state.current_understanding}\\n\\n"
                    f"But I should distinguish "
                    f"between what I know and what "
                    f"I infer.\\n\\n"
                    f"My confidence is "
                    f"{state.confidence}.\\n\\n"
                    f"I would need additional evidence "
                    f"to explain the causal relationship "
                    f"with high confidence."
                )


            if memories:

                return (
                    "I found related memories, "
                    "but I do not yet have enough "
                    "reasoning capability to establish "
                    "a reliable causal explanation.\\n\\n"
                    "Relevant memory:\\n"
                    + "\\n".join(
                        f"- {e.content}"
                        for e in memories[:3]
                    )
                )'''

new = '''        if text.startswith("why"):

            states = self.search_states(
                message
            )

            if states:

                state = states[0]

                return (
                    f"My current understanding is:\\n\\n"
                    f"{state.current_understanding}\\n\\n"
                    f"But I should distinguish "
                    f"between what I know and what "
                    f"I infer.\\n\\n"
                    f"My confidence is "
                    f"{state.confidence}.\\n\\n"
                    f"I would need additional evidence "
                    f"to explain the causal relationship "
                    f"with high confidence."
                )

            # No matching reasoning state -- fall through to the
            # real cognitive_response() / model + RAG path below,
            # same as "tell me about" does after patch 019.'''

if "fall through to the" in content and "real cognitive_response() / model + RAG path below" in content:
    print("SKIP: WHY QUESTIONS branch already fixed.")
elif content.count(old) == 1:
    content = content.replace(old, new, 1)
    TARGET.write_text(content)
    print("OK: removed over-broad raw-ledger-dump fallback from "
          "WHY QUESTIONS branch.")
else:
    print("ERROR: WHY QUESTIONS anchor not found or not unique "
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
print('  (type: why?)')
print('  -> should now reach the real model, not a memory dump')

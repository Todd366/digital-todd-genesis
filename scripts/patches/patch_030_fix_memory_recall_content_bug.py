"""
Patch 030 -- third instance of the entry.content bug, found on a
systematic top-to-bottom audit of answer()'s full dispatch tree
(Todd explicitly asked whether the earlier inspection was rigorous
-- it wasn't fully; this is the proof and the fix).

Patches 019 and 021 fixed OVER-BROAD TRIGGERS that routed into
raw ledger dumps ("tell me about", bare "why"). But the legitimate,
narrow triggers -- "what do you know" / "what do you remember" --
still had the underlying display bug untouched: entry.content is
the orchestrator's own past canned respond() template output (per
adaptive_orchestrator.py's ledger.append call: content=
trace["response"]), not real knowledge and not the actual past
user message (that's stored separately as entry.subject). So even
a properly-intentioned "what do you remember?" query was showing
Todd his own system's recycled template fragments, not anything
meaningful.

Fix: use entry.subject (the real past user message) instead of
entry.content, and frame it honestly as "topics we've discussed"
rather than implying it's retrieved knowledge.

Run from repo root:
    python3 patch_030_fix_memory_recall_content_bug.py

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

old = '''            if memories:

                response = (
                    "Here is what I currently "
                    "have in memory:\\n\\n"
                )

                for entry in memories[:5]:

                    response += (
                        f"- {entry.content}\\n"
                    )

                return response'''

NL = chr(10)
new_lines = [
    "            if memories:",
    "",
    "                topics = []",
    "                for entry in memories[:5]:",
    "                    subj = getattr(entry, 'subject', None)",
    "                    if subj and subj not in topics:",
    "                        topics.append(subj)",
    "",
    "                if topics:",
    "                    response = (",
    "                        \"Topics we've actually discussed \"",
    "                        \"that relate to this:\" + chr(10) + chr(10)",
    "                    )",
    "                    for t in topics:",
    "                        response += f\"- {t}\" + chr(10)",
    "                    return response",
]
new = NL.join(new_lines)

if "Topics we've actually discussed" in content:
    print("SKIP: memory-recall content bug already fixed.")
elif content.count(old) == 1:
    content = content.replace(old, new, 1)
    TARGET.write_text(content)
    print("OK: memory-recall handler now uses entry.subject (real "
          "past messages) instead of entry.content (canned "
          "template output).")
else:
    print("ERROR: memory-recall anchor not found or not unique "
          "(file may already differ). Aborting -- no changes written.")
    sys.exit(1)

try:
    py_compile.compile(str(TARGET), doraise=True)
    print("OK: engine.py compiles cleanly after patch.")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR after patch:")
    print(e)
    sys.exit(1)

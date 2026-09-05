"""
Patch 019 -- the real root cause of the "generic fallback" bug.

Full root-cause chain, verified by reading every layer:

1. answer() has a "MEMORY QUESTIONS" branch triggered by ANY
   message containing "what do you know", "what do you remember",
   OR "tell me about" -- that last one is not a memory-recall
   phrase, it's an ordinary way to ask about literally anything.

2. That branch calls search_memory(), which searches
   self.ledger.all_entries() by word-overlap and returns matches
   using entry.content.

3. CognitiveEntry.content is NOT the past user message -- per
   core/cognitive_os/adaptive_orchestrator.py's ledger.append()
   call, content=trace["response"] (the orchestrator's own
   internal canned respond() template output, e.g. "I recognise
   this as a goal or creation intention..."), while the actual
   past user message is stored separately as `subject`.

4. So "tell me about X" -> routes to memory search -> finds past
   ledger entries whose SYSTEM-GENERATED content happens to share
   generic words ("tell", "about") with the current message ->
   prints those canned template fragments back verbatim as if
   they were retrieved knowledge, completely bypassing
   cognitive_response() (the LLM + knowledge-library RAG path)
   entirely.

This is why "hi buddy tell me about trading department" never
reached the model at all, every single time, deterministically --
it's not sampling variance, not a context bug, not evidence
pollution. It's a routing bug that intercepts an enormous class
of ordinary questions before they ever reach real cognitive
processing.

Fix: remove "tell me about" from the memory-question trigger.
"what do you know" and "what do you remember" are genuine,
specific memory-recall phrasings and stay. "Tell me about X" now
falls through to cognitive_response() where it belongs -- which
is exactly where the knowledge-library RAG wiring (patches
011-015) actually applies.

Run from repo root:
    python3 patch_019_fix_tell_me_about_routing.py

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

old = '''        if (
            "what do you know" in text
            or "what do you remember" in text
            or "tell me about" in text
        ):'''

new = '''        if (
            "what do you know" in text
            or "what do you remember" in text
        ):'''

if content.count(new) >= 1 and content.count(old) == 0:
    print("SKIP: 'tell me about' already removed from memory-question trigger.")
elif content.count(old) == 1:
    content = content.replace(old, new, 1)
    TARGET.write_text(content)
    print("OK: removed over-broad 'tell me about' trigger from "
          "the memory-question branch.")
else:
    print("ERROR: condition anchor not found or not unique "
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
print('  (type: hi buddy tell me about trading department)')
print('  -> should now reach the real model + knowledge library,')
print('     not the canned ledger-content dump')
print('  (type: what do you remember)')
print('  -> memory-recall phrasing should still work unchanged')

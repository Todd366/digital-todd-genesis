"""
Patch 014 -- tighten evidence caps for real safety margin.

After patches 012+013, the worst-case measured scenario came in
at only 9 tokens under budget using a char/4 rough token
estimate. That heuristic isn't a real tokenizer count -- it can
easily be off 10-20% depending on punctuation/number density,
which this prompt has plenty of (prices, percentages, confidence
scores). A 9-token margin is not a safety margin, it's a coin
flip. Rather than trust that estimate, cutting evidence caps
further to build in real headroom:

  _MAX_ITEM_CHARS: 220 -> 150
  _MAX_TOTAL_EVIDENCE_CHARS: 1200 -> 700

This trims roughly 125 more tokens off the worst case (500 char
reduction / ~4 chars per token), taking the estimated margin from
9 tokens to roughly 130+ tokens -- genuinely safe rather than
borderline.

Run from repo root:
    python3 patch_014_tighten_evidence_caps.py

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

old = '''        _MAX_ITEM_CHARS = 220
        _MAX_TOTAL_EVIDENCE_CHARS = 1200'''

new = '''        _MAX_ITEM_CHARS = 150
        _MAX_TOTAL_EVIDENCE_CHARS = 700'''

if "_MAX_ITEM_CHARS = 150" in content:
    print("SKIP: evidence caps already tightened.")
elif content.count(old) == 1:
    content = content.replace(old, new, 1)
    TARGET.write_text(content)
    print("OK: tightened evidence caps (220->150, 1200->700).")
else:
    print("ERROR: evidence cap anchor not found or not unique "
          "(file may already differ). Aborting -- no changes written.")
    sys.exit(1)

try:
    py_compile.compile(str(TARGET), doraise=True)
    print("OK: engine.py compiles cleanly after patch.")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR after patch:")
    print(e)
    sys.exit(1)

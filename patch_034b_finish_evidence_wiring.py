"""
Patch 034b -- finish patch 034. The classifier and the bridge
output (populate_contradictions) already landed correctly; only
the final call site -- detect_self_correction()'s call to
record_correction() -- failed to match, because the real file's
whitespace formatting differs from what patch 034 guessed.

This uses a whitespace-tolerant regex instead of a literal string
match, so formatting differences (blank lines, indentation style)
can't cause a second silent mismatch.

Run from repo root:
    python3 patch_034b_finish_evidence_wiring.py

Idempotent: safe to re-run.
"""

import pathlib
import re
import sys
import py_compile

TARGET = pathlib.Path("core/cognitive_os/adaptive_orchestrator.py")

if not TARGET.exists():
    print(f"ERROR: {TARGET} not found. Run this from the repo "
          f"root (~/digital-todd-genesis).")
    sys.exit(1)

content = TARGET.read_text()

if "evidence_level=contradiction.get" in content:
    print("SKIP: evidence_level already wired into the "
          "record_correction() call.")
    sys.exit(0)

if "def classify_evidence_level" not in content:
    print("ERROR: classify_evidence_level() not found. Run "
          "patch_034_evidence_tagged_corrections.py first -- it "
          "already succeeded on parts 1 and 2, this only needs "
          "to finish part 3.")
    sys.exit(1)

# Whitespace-tolerant pattern: matches the new_confidence= kwarg
# and its contradiction.get("incoming_confidence", 0.0) value,
# followed by the closing parens of record_correction(...) and
# the outer correction = (...) assignment, regardless of exact
# indentation or blank-line placement.
pattern = re.compile(
    r'(new_confidence=\s*'
    r'contradiction\.get\(\s*'
    r'"incoming_confidence",\s*'
    r'0\.0\s*'
    r'\)'
    r')'
    r'(\s*\)\s*\))',
    re.DOTALL,
)

matches = pattern.findall(content)
if len(matches) != 1:
    print(f"ERROR: expected exactly 1 match for the "
          f"new_confidence/closing-parens pattern, found "
          f"{len(matches)}. Aborting -- no changes written. "
          f"This means the file structure differs more than "
          f"expected; paste the detect_self_correction() method "
          f"again and I'll handle it as a direct edit instead.")
    sys.exit(1)

def replacement(m):
    return (
        m.group(1)
        + ",\n\n                    evidence_level="
        + "contradiction.get(\n"
        + '                        "evidence_level", "E5"\n'
        + "                    )"
        + m.group(2)
    )

new_content = pattern.sub(replacement, content, count=1)

TARGET.write_text(new_content)
print("OK: wired evidence_level into the record_correction() "
      "call inside detect_self_correction() (regex-based match, "
      "whitespace-tolerant).")

try:
    py_compile.compile(str(TARGET), doraise=True)
    print("OK: adaptive_orchestrator.py compiles cleanly after "
          "patch.")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR after patch:")
    print(e)
    sys.exit(1)

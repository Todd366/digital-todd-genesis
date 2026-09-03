"""
Patch 010 -- revert core/reality, core/decision, core/planning,
core/market.

Patch 009 archived these because they're unreachable from the two
live entrypoints. That reachability check was correct, but
incomplete: it didn't check for indirect (transitive) dependency
from the test suite. tests/test_semantic_workspace.py imports
runtime/research/research_loop.py, which imports core/reality,
core/decision, and core/planning; core/decision/trading_brain.py
in turn imports core/market. Archiving any of these broke that
one test.

core/lineage had the same direct-import relationship and was
already correctly excluded in patch 009's exclusion list.

Full transitive closure was computed this time (every import
reachable from every file in tests/, followed recursively) to
confirm these four are the complete set -- nothing else archived
by patch 009 is needed by the test suite.

This does not touch anything else from patch 009. The other 39
archived directories are unaffected.

Run from repo root:
    python3 patch_010_revert_reality_decision_planning.py

Idempotent: skips any directory not currently archived.
"""

import pathlib
import subprocess
import sys

REPO_ROOT = pathlib.Path(".")
ARCHIVE_ROOT = pathlib.Path("archive/2026-09-03-unreachable")

RESTORE = ["core/reality", "core/decision", "core/planning", "core/market"]

if not pathlib.Path("interfaces/cli/digital_todd.py").exists():
    print("ERROR: run this from the repo root (~/digital-todd-genesis).")
    sys.exit(1)

result = subprocess.run(
    ["git", "rev-parse", "--is-inside-work-tree"],
    capture_output=True, text=True
)
if result.returncode != 0:
    print("ERROR: not inside a git repository. Aborting.")
    sys.exit(1)

restored = 0
skipped = 0

for rel in RESTORE:

    src = ARCHIVE_ROOT / rel
    dest = pathlib.Path(rel)

    if not src.exists():
        print(f"SKIP (not currently archived): {rel}")
        skipped += 1
        continue

    if dest.exists():
        print(f"SKIP (already restored): {rel}")
        skipped += 1
        continue

    dest.parent.mkdir(parents=True, exist_ok=True)

    result = subprocess.run(
        ["git", "mv", str(src), str(dest)],
        capture_output=True, text=True
    )

    if result.returncode != 0:
        print(f"ERROR restoring {rel}: {result.stderr.strip()}")
        sys.exit(1)

    print(f"RESTORED: {rel}")
    restored += 1

print()
print(f"Restored: {restored}  Skipped: {skipped}")
print()
print("Verify with:")
print("  python3 -m pytest tests/ -v")
print("  (expect 45 passed, 0 failed)")

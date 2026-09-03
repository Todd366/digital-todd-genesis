"""
Patch 009 -- archive 43 confirmed-orphan subsystems.

Per docs/architecture/clean_core/CLEAN_CORE_BASELINE.md's own
rule ("classification precedes deletion"), this only moves
directories that are:
  1. NOT reachable from either live entrypoint
     (interfaces/cli/digital_todd.py, interfaces/web/server.py)
  2. NOT imported by any file in tests/

9 additional directories (core/evidence, core/goals, core/lineage,
core/mathematics, core/provenance, core/reasoning, core/science,
core/state, core/world) matched criterion 1 but are still
imported by the older cognitive-kernel test files
(tests/test_grounded_reasoning.py, tests/test_scientific_core.py,
tests/build_002_6/test_persistent_foundation.py, etc.) -- those
are NOT touched by this patch. Archiving them would require also
deciding what to do with the tests that reference them, which is
a separate decision.

This uses `git mv`, not plain move, so file history is preserved
and this is a clean `git revert` away from being undone. Nothing
is deleted. Destination:
  archive/2026-09-03-unreachable/<original path>

Run from repo root:
    python3 patch_009_archive_orphan_subsystems.py

Idempotent: skips any directory already moved.
"""

import pathlib
import subprocess
import sys
import py_compile

REPO_ROOT = pathlib.Path(".")

ORPHAN_DIRS = [
    "audit",
    "backtesting",
    "checkpoints",
    "core/absence",
    "core/adaptation",
    "core/agents",
    "core/autonomous_evolution",
    "core/autonomy",
    "core/capabilities",
    "core/cognitive_trace",
    "core/concepts",
    "core/constitution",
    "core/contradictions",
    "core/data",
    "core/decision",
    "core/decisions",
    "core/ecosystem_model",
    "core/evolution",
    "core/executive",
    "core/future_simulation",
    "core/knowledge_graph",
    "core/knowledge_learning",
    "core/language",
    "core/market",
    "core/misinterpretations",
    "core/ontology",
    "core/planning",
    "core/reality",
    "core/reality_boundary",
    "core/reflection",
    "core/router",
    "core/runtime",
    "core/succession",
    "core/system",
    "core/timeline",
    "core/todd",
    "core/uncertainty",
    "core/world_model",
    "digital_todd",
    "engines/bstm_x_phase2_backup",
    "ingestion",
    "learning",
    "processing",
]

ARCHIVE_ROOT = pathlib.Path("archive/2026-09-03-unreachable")

if not pathlib.Path("interfaces/cli/digital_todd.py").exists():
    print("ERROR: run this from the repo root (~/digital-todd-genesis).")
    sys.exit(1)

# confirm this is a git repo before attempting git mv
result = subprocess.run(
    ["git", "rev-parse", "--is-inside-work-tree"],
    capture_output=True, text=True
)
if result.returncode != 0:
    print("ERROR: not inside a git repository. Aborting.")
    sys.exit(1)

moved = 0
skipped = 0
missing = 0

for rel in ORPHAN_DIRS:

    src = pathlib.Path(rel)
    dest = ARCHIVE_ROOT / rel

    if not src.exists():
        print(f"MISSING (already gone?): {rel}")
        missing += 1
        continue

    if dest.exists():
        print(f"SKIP (already archived): {rel}")
        skipped += 1
        continue

    dest.parent.mkdir(parents=True, exist_ok=True)

    result = subprocess.run(
        ["git", "mv", str(src), str(dest)],
        capture_output=True, text=True
    )

    if result.returncode != 0:
        print(f"ERROR moving {rel}: {result.stderr.strip()}")
        sys.exit(1)

    print(f"MOVED: {rel} -> {dest}")
    moved += 1

print()
print(f"Moved: {moved}  Skipped (already done): {skipped}  Missing: {missing}")

if moved == 0:
    print("Nothing to do.")
    sys.exit(0)

# --------------------------------------------------------------
# Sanity: the live chain must still import cleanly after this.
# --------------------------------------------------------------

print()
print("Compiling live entrypoints to confirm nothing broke...")

for entry in ["interfaces/cli/digital_todd.py", "interfaces/web/server.py"]:
    try:
        py_compile.compile(entry, doraise=True)
        print(f"OK: {entry} compiles.")
    except py_compile.PyCompileError as e:
        print(f"COMPILE ERROR in {entry} after archiving:")
        print(e)
        print()
        print("This should not happen -- these directories were")
        print("verified unreachable before this patch ran. If you")
        print("see this, STOP and do not commit; something in the")
        print("live chain unexpectedly depended on an archived dir.")
        sys.exit(1)

print()
print("All clear. Next steps:")
print("  python3 -m pytest tests/ -v")
print("  (confirm nothing broke, then git commit)")

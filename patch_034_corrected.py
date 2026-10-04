"""
Patch 034-corrected -- replaces both patch_034 and patch_034b.

Root cause of the previous failure: patch_034 computed all three
changes to adaptive_orchestrator.py in memory, then wrote to disk
ONCE at the very end. When part 3's anchor failed to match and
called sys.exit(1), the script exited before that final write --
so parts 1 and 2 (which genuinely succeeded) were silently
discarded, despite printing "OK". The file was never actually
touched. That's the exact class of false-success bug this whole
session exists to catch, and it happened in the tooling itself.

This version writes to disk after EACH successful step. A later
failure can still abort the script, but it can never erase
progress that already landed.

Also: correction_engine.py's evidence_level parameter (added by
the original patch_034) already succeeded and persisted correctly
-- verify with:
    grep -c "evidence_level" core/self_correction/correction_engine.py
That part needs no repair; this patch only re-does the
adaptive_orchestrator.py side, using the whitespace-tolerant
regex already verified correct against your actual file content.

Run from repo root:
    python3 patch_034_corrected.py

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

# ---------------------------------------------------------------
# Step 1: classify_evidence_level() function -- write immediately.
# ---------------------------------------------------------------

content = TARGET.read_text()
NL = chr(10)

if "def classify_evidence_level" in content:
    print("SKIP (step 1): classify_evidence_level() already "
          "present.")
else:
    classifier_lines = [
        "def classify_evidence_level(source):",
        "    mapping = {",
        "        'explicit_user_statement': 'E3',",
        "        'identity': 'E1',",
        "        'user_input': 'E5',",
        "        'internal': 'E5',",
        "        'research_cycle': 'E7',",
        "        'active_semantic_memory': 'E5',",
        "    }",
        "    return mapping.get(source, 'E5')",
        "",
        "",
    ]
    classifier = NL.join(classifier_lines)
    class_anchor = "class AdaptiveGroundedOrchestrator("
    if content.count(class_anchor) != 1:
        print("ERROR (step 1): class anchor not found or not "
              "unique. Aborting -- no changes written.")
        sys.exit(1)
    content = content.replace(
        class_anchor, classifier + class_anchor, 1
    )
    TARGET.write_text(content)
    print("OK (step 1): added classify_evidence_level(), written "
          "to disk.")

# Re-read to guarantee we're working from what's actually on disk,
# not an in-memory assumption.
content = TARGET.read_text()

# ---------------------------------------------------------------
# Step 2: wire it into populate_contradictions()'s bridge output
# -- write immediately.
# ---------------------------------------------------------------

if "'evidence_level': classify_evidence_level" in content:
    print("SKIP (step 2): evidence_level already wired into "
          "populate_contradictions().")
else:
    old_bridge_item = '''            bridged.append({
                'existing': (
                    f"{older.get('subject','')} "
                    f"{older.get('predicate','')} "
                    f"{older.get('value','')}"
                ),
                'incoming': (
                    f"{newer.get('subject','')} "
                    f"{newer.get('predicate','')} "
                    f"{newer.get('value','')}"
                ),
                'existing_confidence': older.get('confidence', 0.0),
                'incoming_confidence': newer.get('confidence', 0.0),
            })'''
    new_bridge_item = '''            bridged.append({
                'existing': (
                    f"{older.get('subject','')} "
                    f"{older.get('predicate','')} "
                    f"{older.get('value','')}"
                ),
                'incoming': (
                    f"{newer.get('subject','')} "
                    f"{newer.get('predicate','')} "
                    f"{newer.get('value','')}"
                ),
                'existing_confidence': older.get('confidence', 0.0),
                'incoming_confidence': newer.get('confidence', 0.0),
                'evidence_level': classify_evidence_level(
                    newer.get('source', '')
                ),
            })'''
    if content.count(old_bridge_item) != 1:
        print("ERROR (step 2): bridge-item anchor not found or "
              "not unique. Step 1 already succeeded and is safe "
              "to keep. Aborting here -- paste back "
              "populate_contradictions() and I'll fix precisely.")
        sys.exit(1)
    content = content.replace(old_bridge_item, new_bridge_item, 1)
    TARGET.write_text(content)
    print("OK (step 2): wired evidence_level into "
          "populate_contradictions() bridge output, written to "
          "disk.")

content = TARGET.read_text()

# ---------------------------------------------------------------
# Step 3: wire it into the record_correction() call -- the
# whitespace-tolerant regex already verified correct against the
# real file content.
# ---------------------------------------------------------------

if "evidence_level=contradiction.get" in content:
    print("SKIP (step 3): evidence_level already wired into the "
          "record_correction() call.")
else:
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
        print(f"ERROR (step 3): expected 1 match, found "
              f"{len(matches)}. Steps 1 and 2 already succeeded "
              f"and are safe to keep. Paste back "
              f"detect_self_correction() and I'll fix this "
              f"precisely as a direct edit.")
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

    content = pattern.sub(replacement, content, count=1)
    TARGET.write_text(content)
    print("OK (step 3): wired evidence_level into the "
          "record_correction() call, written to disk.")

try:
    py_compile.compile(str(TARGET), doraise=True)
    print()
    print("OK: adaptive_orchestrator.py compiles cleanly. All "
          "three steps verified on disk.")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR after patch:")
    print(e)
    sys.exit(1)

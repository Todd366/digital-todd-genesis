"""
Patch 034 -- stop treating every self-correction as equally
certain. Tag each one with its actual evidence level (E1-E7).

Direct continuation of patch 031: contradiction detection is now
wired and live, but record_correction() has no concept of HOW
certain the correction is -- a contradiction between two
"internal" (system-inferred, E5) facts gets recorded with the
same weight as a contradiction against Todd's own explicit
statement (E3, first-person testimony). That's exactly what
core_judgment.py's EVIDENCE_HIERARCHY (added earlier today) exists
to prevent: "the hierarchy prevents treating all statements as
equally established." Adding the hierarchy as reference text and
then not using it anywhere is the same class of gap as the dead
contradiction wire -- philosophy present, nothing actually reading
it.

classify_evidence_level() mapping, verified against every source
tag that actually appears in the live knowledge graph:
    explicit_user_statement -> E3 (first-person testimony)
    identity                -> E1 (seeded direct fact)
    user_input               -> E5 (extracted/inferred)
    internal                 -> E5 (system-inferred)
    research_cycle           -> E7 (hypothesis/speculation)
    active_semantic_memory   -> E5 (graph-traversal inference)
    anything else             -> E5 (safe default, never over-trust
                                  an unrecognized source)

Requires patch 031 to already be applied (needs
populate_contradictions() and the 'source' field flowing through
KnowledgeGraph facts).

Run from repo root:
    python3 patch_034_evidence_tagged_corrections.py

Idempotent: safe to re-run.
"""

import pathlib
import sys
import py_compile

CORRECTION_FILE = pathlib.Path(
    "core/self_correction/correction_engine.py"
)
ORCHESTRATOR_FILE = pathlib.Path(
    "core/cognitive_os/adaptive_orchestrator.py"
)

for f in (CORRECTION_FILE, ORCHESTRATOR_FILE):
    if not f.exists():
        print(f"ERROR: {f} not found. Run this from the repo root "
              f"(~/digital-todd-genesis).")
        sys.exit(1)

# ---------------------------------------------------------------
# Part 1: add evidence_level to record_correction()'s signature
# and stored dict.
# ---------------------------------------------------------------

correction_content = CORRECTION_FILE.read_text()

old_sig = '''    def record_correction(
        self,
        cycle_id: str,
        original_belief: str,
        corrected_belief: str,
        reason: str,
        old_confidence: float,
        new_confidence: float
    ):

        correction = {

            "cycle_id":
                cycle_id,

            "timestamp":
                self._timestamp(),

            "original_belief":
                original_belief,

            "corrected_belief":
                corrected_belief,

            "reason":
                reason,

            "old_confidence":
                old_confidence,

            "new_confidence":
                new_confidence
        }'''

new_sig = '''    def record_correction(
        self,
        cycle_id: str,
        original_belief: str,
        corrected_belief: str,
        reason: str,
        old_confidence: float,
        new_confidence: float,
        evidence_level: str = "E5"
    ):

        correction = {

            "cycle_id":
                cycle_id,

            "timestamp":
                self._timestamp(),

            "original_belief":
                original_belief,

            "corrected_belief":
                corrected_belief,

            "reason":
                reason,

            "old_confidence":
                old_confidence,

            "new_confidence":
                new_confidence,

            "evidence_level":
                evidence_level
        }'''

if "evidence_level" in correction_content:
    print("SKIP: evidence_level already present in "
          "correction_engine.py.")
elif correction_content.count(old_sig) == 1:
    correction_content = correction_content.replace(
        old_sig, new_sig, 1
    )
    CORRECTION_FILE.write_text(correction_content)
    print("OK: added evidence_level param (default 'E5') to "
          "record_correction().")
else:
    print("ERROR: record_correction anchor not found or not "
          "unique in correction_engine.py. Aborting -- no "
          "changes written to that file.")
    sys.exit(1)

try:
    py_compile.compile(str(CORRECTION_FILE), doraise=True)
    print("OK: correction_engine.py compiles cleanly after patch.")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR in correction_engine.py after patch:")
    print(e)
    sys.exit(1)

# ---------------------------------------------------------------
# Part 2: classify_evidence_level() + wire it into
# populate_contradictions() (from patch 031) and the
# record_correction() call inside detect_self_correction().
# ---------------------------------------------------------------

orch_content = ORCHESTRATOR_FILE.read_text()

NL = chr(10)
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

if "def classify_evidence_level" in orch_content:
    print("SKIP: classify_evidence_level() already present.")
else:
    class_anchor = "class AdaptiveGroundedOrchestrator("
    if orch_content.count(class_anchor) != 1:
        print("ERROR: class anchor not found or not unique. "
              "Aborting part 2 -- no changes written to "
              "adaptive_orchestrator.py.")
        sys.exit(1)
    orch_content = orch_content.replace(
        class_anchor, classifier + class_anchor, 1
    )
    print("OK: added classify_evidence_level() function.")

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

if "'evidence_level': classify_evidence_level" in orch_content:
    print("SKIP: evidence_level already wired into "
          "populate_contradictions().")
elif orch_content.count(old_bridge_item) == 1:
    orch_content = orch_content.replace(
        old_bridge_item, new_bridge_item, 1
    )
    print("OK: wired evidence_level into populate_contradictions() "
          "bridge output.")
else:
    print("ERROR: bridge-item anchor not found or not unique -- "
          "does not match patch 031's output. Aborting -- no "
          "changes written to adaptive_orchestrator.py. (Did "
          "patch 031 apply successfully first?)")
    sys.exit(1)

old_record_call = '''                self.corrections.record_correction(
                    cycle_id=trace["cycle_id"],
                    original_belief=contradiction["existing"],
                    corrected_belief=contradiction["incoming"],
                    reason="contradiction_detected",
                    old_confidence=contradiction[
                        "existing_confidence"
                    ],
                    new_confidence=contradiction[
                        "incoming_confidence"
                    ]
                )'''

new_record_call = '''                self.corrections.record_correction(
                    cycle_id=trace["cycle_id"],
                    original_belief=contradiction["existing"],
                    corrected_belief=contradiction["incoming"],
                    reason="contradiction_detected",
                    old_confidence=contradiction[
                        "existing_confidence"
                    ],
                    new_confidence=contradiction[
                        "incoming_confidence"
                    ],
                    evidence_level=contradiction.get(
                        "evidence_level", "E5"
                    )
                )'''

if "evidence_level=contradiction.get" in orch_content:
    print("SKIP: evidence_level already passed through to "
          "record_correction() call.")
elif orch_content.count(old_record_call) == 1:
    orch_content = orch_content.replace(
        old_record_call, new_record_call, 1
    )
    print("OK: wired evidence_level through to "
          "record_correction() call.")
else:
    print("ERROR: record_correction call-site anchor not found "
          "or not unique -- this needs to match your actual "
          "detect_self_correction() body exactly. Paste back "
          "the full detect_self_correction() method (it's "
          "around line 270-330 in adaptive_orchestrator.py) and "
          "I'll fix the anchor precisely. No changes written.")
    sys.exit(1)

ORCHESTRATOR_FILE.write_text(orch_content)

try:
    py_compile.compile(str(ORCHESTRATOR_FILE), doraise=True)
    print("OK: adaptive_orchestrator.py compiles cleanly after "
          "patch.")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR in adaptive_orchestrator.py after patch:")
    print(e)
    sys.exit(1)

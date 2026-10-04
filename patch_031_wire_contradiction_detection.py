"""
Patch 031 -- close the self-correction gap found in the deep
audit: wire real, already-working contradiction detection into
the trigger that has never fired automatically.

Confirmed by reading every relevant file: detect_self_correction()
is correctly built and correctly gated ("a low-confidence
conclusion is not automatically a correction") -- but it only
acts on workspace["contradictions"], and NOTHING in the entire
live codebase ever wrote to that field. The infrastructure was
honest; the wire was never plugged in.

The fix reuses what already exists and is already verified
correct: self.graph (a real KnowledgeGraph, inherited from
SemanticCognitiveOrchestrator, already written to every cycle
with meaningful source tags like "explicit_user_statement" and
"user_input") already has a working detect_contradictions()
method -- the exact same one already verified correct for the
"who is Todd" identity handler (pairwise same-subject/predicate,
different-value fact comparison).

IMPORTANT: run audit_knowledge_graph_pollution.py --apply FIRST
if you haven't already (see the separate commit for that). The
production knowledge graph previously had 104 of 109 "facts" as
self-referential bookkeeping noise (TEST: artifacts, orphaned
research_cycle data, internal graph-traversal records). Wiring
this against that polluted data would have flooded the correction
ledger with garbage. Against the cleaned 5-fact set, verified zero
false contradictions.

This bridges detect_contradictions() output into
workspace["contradictions"] in the shape detect_self_correction()
expects, right before it runs. Guards against re-recording the
same unresolved contradiction every single cycle (which would
otherwise flood the correction ledger) with an in-memory
processed-set, scoped to the orchestrator's lifetime (one CLI
session).

Run from repo root:
    python3 patch_031_wire_contradiction_detection.py

Idempotent: safe to re-run.
"""

import pathlib
import sys
import py_compile

TARGET = pathlib.Path("core/cognitive_os/adaptive_orchestrator.py")

if not TARGET.exists():
    print(f"ERROR: {TARGET} not found. Run this from the repo root "
          f"(~/digital-todd-genesis).")
    sys.exit(1)

content = TARGET.read_text()

# ---------------------------------------------------------------
# 1. Add the processed-contradictions set to __init__.
# ---------------------------------------------------------------

old_init_tail = '''        self.knowledge_library = (
            KnowledgeLibraryRuntime()
        )'''

new_init_tail = '''        self.knowledge_library = (
            KnowledgeLibraryRuntime()
        )

        self._processed_contradictions = set()'''

if "_processed_contradictions" in content:
    print("SKIP: processed-contradictions tracking already present.")
elif content.count(old_init_tail) == 1:
    content = content.replace(old_init_tail, new_init_tail, 1)
    print("OK: added _processed_contradictions tracking set.")
else:
    print("ERROR: __init__ anchor not found or not unique. "
          "Aborting -- no changes written.")
    sys.exit(1)

# ---------------------------------------------------------------
# 2. Add the bridge method.
# ---------------------------------------------------------------

NL = chr(10)
bridge_lines = [
    "    def populate_contradictions(self, trace):",
    "        found = self.graph.detect_contradictions()",
    "",
    "        bridged = []",
    "        for item in found:",
    "            first = item.get('first', {})",
    "            second = item.get('second', {})",
    "",
    "            older, newer = (",
    "                (first, second)",
    "                if first.get('timestamp', '')",
    "                <= second.get('timestamp', '')",
    "                else (second, first)",
    "            )",
    "",
    "            signature = (",
    "                older.get('subject', ''), older.get('predicate', ''),",
    "                older.get('value', ''), newer.get('value', ''),",
    "            )",
    "            if signature in self._processed_contradictions:",
    "                continue",
    "            self._processed_contradictions.add(signature)",
    "",
    "            bridged.append({",
    "                'existing': (",
    "                    f\"{older.get('subject','')} \"",
    "                    f\"{older.get('predicate','')} \"",
    "                    f\"{older.get('value','')}\"",
    "                ),",
    "                'incoming': (",
    "                    f\"{newer.get('subject','')} \"",
    "                    f\"{newer.get('predicate','')} \"",
    "                    f\"{newer.get('value','')}\"",
    "                ),",
    "                'existing_confidence': older.get('confidence', 0.0),",
    "                'incoming_confidence': newer.get('confidence', 0.0),",
    "            })",
    "",
    "        trace['workspace']['contradictions'] = bridged",
    "        return trace",
    "",
]
bridge = NL.join(bridge_lines)

old_call = '''        corrections = (
            self.detect_self_correction(
                trace
            )
        )'''

new_call = '''        trace = self.populate_contradictions(trace)

        corrections = (
            self.detect_self_correction(
                trace
            )
        )'''

if "def populate_contradictions" in content:
    print("SKIP: populate_contradictions() already present.")
else:
    method_anchor = "    def detect_self_correction("
    if content.count(method_anchor) != 1:
        print("ERROR: detect_self_correction anchor not found or "
              "not unique. Aborting -- no changes written.")
        sys.exit(1)
    content = content.replace(
        method_anchor, bridge + method_anchor, 1
    )
    print("OK: added populate_contradictions() bridge method.")

if "trace = self.populate_contradictions(trace)" in content:
    print("SKIP: bridge already wired into cycle().")
elif content.count(old_call) == 1:
    content = content.replace(old_call, new_call, 1)
    print("OK: wired populate_contradictions() into cycle() before "
          "detect_self_correction().")
else:
    print("ERROR: cycle() call-site anchor not found or not "
          "unique. Aborting -- no changes written.")
    sys.exit(1)

TARGET.write_text(content)

try:
    py_compile.compile(str(TARGET), doraise=True)
    print("OK: adaptive_orchestrator.py compiles cleanly after patch.")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR after patch:")
    print(e)
    sys.exit(1)

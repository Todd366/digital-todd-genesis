"""
Audit + clean test-artifact pollution from data/knowledge/knowledge_graph.json.

Found by testing patch 031 (contradiction-detection wiring): the
production knowledge graph file contains facts that are clearly
debug/test artifacts, not real knowledge -- e.g. subjects starting
with "TEST:", subjects containing "hypothesis_id" or an embedded
"confidence 0.NN" string. No current code generates these strings
(grepped the entire live codebase, zero matches) -- they're legacy
data sitting in production from some earlier session, not an
active bug.

This matters right now because patch 031 wires real contradiction
detection into the self-correction pipeline, and this polluted
data would flood the correction ledger with ~100+ garbage entries
instead of real corrections about Todd.

DEFAULT MODE: dry-run. Shows exactly what would be removed,
changes nothing. Pass --apply to actually clean, which first makes
a timestamped backup of the original file.

Run from repo root:
    python3 audit_knowledge_graph_pollution.py
    python3 audit_knowledge_graph_pollution.py --apply
"""

import json
import pathlib
import shutil
import sys
from datetime import datetime, timezone
from core.paths import dt_path

GRAPH_PATH = pathlib.Path(dt_path("data/knowledge/knowledge_graph.json"))


def is_polluted(fact, scan_subjects):
    subject = str(fact.get("subject", ""))
    source = str(fact.get("source", ""))

    if subject.startswith("TEST"):
        return True, "TEST-prefixed subject"
    if "hypothesis_id" in subject:
        return True, "hypothesis_id embedded in subject"
    if "confidence 0." in subject or "confidence 1.0" in subject:
        return True, "confidence value embedded as text in subject"
    if source == "research_cycle":
        return True, (
            "research_cycle source -- hypothesis/prediction "
            "bookkeeping from runtime/research/research_loop.py, "
            "which is orphaned (not reachable from either live "
            "entrypoint) -- not real facts about Todd or BSTM"
        )
    if source == "active_semantic_memory":
        return True, (
            "active_semantic_memory source -- internal graph-"
            "traversal bookkeeping (depth/relation/source_node/"
            "target_node), not a fact about Todd or BSTM"
        )
    if subject in scan_subjects:
        return True, (
            "autonomous_repository_scan self-monitoring group -- "
            "file-count/validation bookkeeping about the repo "
            "itself, not knowledge about Todd or BSTM"
        )
    return False, None


def main():
    apply_changes = "--apply" in sys.argv

    if not GRAPH_PATH.exists():
        print(f"ERROR: {GRAPH_PATH} not found. Run this from the "
              f"repo root (~/digital-todd-genesis).")
        sys.exit(1)

    with open(GRAPH_PATH) as f:
        data = json.load(f)

    facts = data.get("facts", [])
    print(f"Total facts in graph: {len(facts)}")

    scan_subjects = set()
    for fact in facts:
        if (
            str(fact.get("predicate", "")) == "source"
            and str(fact.get("value", "")) == "autonomous_repository_scan"
        ):
            scan_subjects.add(str(fact.get("subject", "")))

    polluted = []
    clean = []
    reasons = {}

    for fact in facts:
        bad, reason = is_polluted(fact, scan_subjects)
        if bad:
            polluted.append(fact)
            reasons[reason] = reasons.get(reason, 0) + 1
        else:
            clean.append(fact)

    print(f"Polluted (test/debug artifacts): {len(polluted)}")
    for reason, count in reasons.items():
        print(f"  - {reason}: {count}")
    print(f"Clean (real facts, kept either way): {len(clean)}")

    print()
    print("Sample of facts that WOULD BE REMOVED:")
    for fact in polluted[:10]:
        print(
            f"  {fact.get('subject','')[:60]!r} | "
            f"{fact.get('predicate','')} | "
            f"{str(fact.get('value',''))[:40]!r} | "
            f"source={fact.get('source','?')}"
        )

    print()
    print("Sample of facts that WOULD BE KEPT:")
    for fact in clean[:10]:
        print(
            f"  {fact.get('subject','')[:60]!r} | "
            f"{fact.get('predicate','')} | "
            f"{str(fact.get('value',''))[:40]!r} | "
            f"source={fact.get('source','?')}"
        )

    remaining_internal = [
        f for f in clean if f.get("source") == "internal"
    ]
    if remaining_internal:
        print()
        print(
            f"Of those kept, {len(remaining_internal)} still have "
            f"source='internal' (vague tag, worth a manual look "
            f"even though they didn't match a pollution pattern):"
        )
        for fact in remaining_internal[:15]:
            print(
                f"  {fact.get('subject','')[:60]!r} | "
                f"{fact.get('predicate','')} | "
                f"{str(fact.get('value',''))[:40]!r}"
            )

    if not apply_changes:
        print()
        print("DRY RUN ONLY -- nothing changed. Review the samples "
              "above. If the 'kept' list looks like real facts and "
              "the 'removed' list looks like genuine test debris, "
              "re-run with --apply to actually clean the file.")
        return

    if not polluted:
        print()
        print("Nothing to clean.")
        return

    # Backup first.
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    backup_path = GRAPH_PATH.with_suffix(f".backup_{timestamp}.json")
    shutil.copy2(GRAPH_PATH, backup_path)
    print()
    print(f"Backed up original to: {backup_path}")

    data["facts"] = clean
    with open(GRAPH_PATH, "w") as f:
        json.dump(data, f, indent=2)

    print(f"Removed {len(polluted)} polluted facts. "
          f"{len(clean)} facts remain.")
    print()
    print("Verify with:")
    print("  python3 -m pytest tests/ -v")
    print("  (should still pass -- this only touched persisted "
          "data, not code)")


if __name__ == "__main__":
    main()

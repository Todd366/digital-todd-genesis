from __future__ import annotations

from typing import Dict

from .ledger import CognitiveLedger


def audit_ledger(ledger: CognitiveLedger) -> Dict[str, int]:
    """
    Basic integrity audit of the cognitive ledger.
    """

    entries = ledger.all_entries()

    unique_ids = {entry.entry_id for entry in entries}

    broken_previous_links = 0

    for entry in entries:
        if (
            entry.previous_entry_id
            and entry.previous_entry_id not in unique_ids
        ):
            broken_previous_links += 1

    return {
        "total_entries": len(entries),
        "unique_entry_ids": len(unique_ids),
        "broken_previous_links": broken_previous_links,
    }

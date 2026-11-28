from __future__ import annotations

import json
from pathlib import Path
from typing import List, Optional

from .entries import CognitiveEntry
from core.paths import dt_path


class CognitiveLedger:
    """
    Append-oriented cognitive memory ledger.

    The ledger preserves historical entries instead of silently
    overwriting previous states.
    """

    def __init__(self, storage_path: str = dt_path("data/cognitive_ledger/ledger.jsonl")):
        self.storage_path = Path(storage_path)
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)

    def append(self, entry: CognitiveEntry) -> CognitiveEntry:
        with self.storage_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry.to_dict(), ensure_ascii=False) + "\n")

        return entry

    def all_entries(self) -> List[CognitiveEntry]:
        if not self.storage_path.exists():
            return []

        entries = []

        with self.storage_path.open("r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()

                if not line:
                    continue

                entries.append(
                    CognitiveEntry.from_dict(json.loads(line))
                )

        return entries

    def get(self, entry_id: str) -> Optional[CognitiveEntry]:
        for entry in self.all_entries():
            if entry.entry_id == entry_id:
                return entry

        return None

    def count(self) -> int:
        return len(self.all_entries())

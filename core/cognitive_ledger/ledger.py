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
    overwriting previous states. Invalid JSONL records are skipped
    during reads and exposed through read_errors; the source file is
    never rewritten or repaired automatically.
    """

    def __init__(self, storage_path: str = dt_path("data/cognitive_ledger/ledger.jsonl")):
        self.storage_path = Path(storage_path)
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self.read_errors = []

    def append(self, entry: CognitiveEntry) -> CognitiveEntry:
        with self.storage_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry.to_dict(), ensure_ascii=False) + "\n")

        return entry

    def all_entries(self) -> List[CognitiveEntry]:
        self.read_errors = []
        if not self.storage_path.exists():
            return []

        entries = []
        # Decode each JSONL record independently so one invalid UTF-8
        # sequence cannot hide later valid records in the append-only file.
        with self.storage_path.open("rb") as f:
            for line_number, raw_line in enumerate(f, start=1):
                try:
                    line = raw_line.decode("utf-8").strip()
                except UnicodeDecodeError as exc:
                    self.read_errors.append({
                        "line": line_number,
                        "error": f"invalid UTF-8: {exc}",
                    })
                    continue

                if not line:
                    continue
                try:
                    data = json.loads(line)
                    if not isinstance(data, dict):
                        raise ValueError("record must be a JSON object")

                    for field in (
                        "entry_id", "entry_type", "content", "created_at",
                        "status",
                    ):
                        if field in data and not isinstance(data[field], str):
                            raise ValueError(
                                f"ledger field '{field}' must be a string"
                            )

                    for field in (
                        "subject", "context", "source_type",
                        "source_reference", "previous_entry_id",
                    ):
                        if field in data and data[field] is not None and not isinstance(data[field], str):
                            raise ValueError(
                                f"ledger field '{field}' must be a string or null"
                            )

                    confidence = data.get("confidence")
                    if confidence is not None and (
                        not isinstance(confidence, (int, float))
                        or isinstance(confidence, bool)
                    ):
                        raise ValueError("ledger confidence must be numeric or null")

                    evidence = data.get("evidence", [])
                    if not isinstance(evidence, list):
                        raise ValueError("ledger evidence must be a list")

                    metadata = data.get("metadata", {})
                    if not isinstance(metadata, dict):
                        raise ValueError("ledger metadata must be an object")

                    entries.append(CognitiveEntry.from_dict(data))
                except (json.JSONDecodeError, TypeError, ValueError) as exc:
                    self.read_errors.append({
                        "line": line_number,
                        "error": str(exc),
                    })

        return entries

    def get(self, entry_id: str) -> Optional[CognitiveEntry]:
        for entry in self.all_entries():
            if entry.entry_id == entry_id:
                return entry
        return None

    def count(self) -> int:
        return len(self.all_entries())

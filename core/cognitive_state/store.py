from __future__ import annotations

import json
from pathlib import Path
from typing import List, Optional

from .state import CognitiveState
from core.paths import dt_path


class CognitiveStateStore:
    """
    Append-only cognitive state history.

    Invalid JSONL records are skipped during reads and exposed through
    read_errors. The original history file is never rewritten automatically.
    """

    def __init__(
        self,
        storage_path: str = dt_path("data/cognitive_state/states.jsonl")
    ):
        self.storage_path = Path(storage_path)
        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self.read_errors = []

    def save(self, state: CognitiveState):
        with self.storage_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(state.to_dict(), ensure_ascii=False) + "\n")
        return state

    def all_states(self) -> List[CognitiveState]:
        self.read_errors = []
        if not self.storage_path.exists():
            return []

        results = []
        # Decode per record so invalid bytes do not prevent recovery
        # of later valid append-only state records.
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

                    text_fields = (
                        "state_id", "subject", "current_understanding",
                        "epistemic_status", "last_updated",
                    )
                    for field in text_fields:
                        if field in data and not isinstance(data[field], str):
                            raise ValueError(
                                f"state field '{field}' must be a string"
                            )

                    for field in (
                        "evidence_ids", "supporting_claims",
                        "contradicting_claims", "unresolved_questions",
                    ):
                        if field in data and (
                            not isinstance(data[field], list)
                            or any(not isinstance(item, str) for item in data[field])
                        ):
                            raise ValueError(
                                f"state field '{field}' must be a string list"
                            )

                    confidence = data.get("confidence")
                    if confidence is not None and (
                        not isinstance(confidence, (int, float))
                        or isinstance(confidence, bool)
                    ):
                        raise ValueError("state confidence must be numeric or null")

                    revision_count = data.get("revision_count", 0)
                    if (
                        not isinstance(revision_count, int)
                        or isinstance(revision_count, bool)
                    ):
                        raise ValueError("state revision_count must be an integer")

                    metadata = data.get("metadata", {})
                    if not isinstance(metadata, dict):
                        raise ValueError("state metadata must be an object")

                    results.append(CognitiveState(**data))
                except (json.JSONDecodeError, TypeError, ValueError) as exc:
                    self.read_errors.append({
                        "line": line_number,
                        "error": str(exc),
                    })

        return results

    def latest_for(self, subject: str) -> Optional[CognitiveState]:
        states = [
            state
            for state in self.all_states()
            if state.subject == subject
        ]
        return states[-1] if states else None

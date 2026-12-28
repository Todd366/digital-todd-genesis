"""
Digital Todd Self-Correction Engine v1.0

Detects and records:

- confidence failures
- contradictory evidence
- incorrect predictions
- knowledge corrections

The engine does not erase history.
Corrections become part of the learning history.
"""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict
from core.paths import dt_path


class SelfCorrectionEngine:

    def __init__(
        self,
        path: str = dt_path("data/corrections/corrections.jsonl")
    ):

        self.path = Path(path)

        self.path.parent.mkdir(
            parents=True,
            exist_ok=True
        )
        self.read_errors = []

    def _timestamp(self):

        return datetime.now(
            timezone.utc
        ).isoformat()

    def record_correction(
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
        }

        with self.path.open(
            "a",
            encoding="utf-8"
        ) as file:

            file.write(
                json.dumps(
                    correction,
                    ensure_ascii=False
                )
                + "\n"
            )

        return correction

    def load_corrections(self):
        self.read_errors = []

        if not self.path.exists():
            return []

        corrections = []
        with self.path.open("rb") as file:
            for line_number, raw_line in enumerate(file, start=1):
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
                    record = json.loads(line)
                    if not isinstance(record, dict):
                        raise ValueError("record must be a JSON object")
                    corrections.append(record)
                except (json.JSONDecodeError, ValueError) as exc:
                    self.read_errors.append({
                        "line": line_number,
                        "error": str(exc),
                    })

        return corrections

    def statistics(self):

        corrections = (
            self.load_corrections()
        )

        return {

            "total_corrections":
                len(corrections),

            "latest_correction":
                corrections[-1]
                if corrections
                else None,

            "read_errors":
                list(self.read_errors)
        }

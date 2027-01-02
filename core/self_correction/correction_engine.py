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
import os
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict
from core.paths import dt_path


class SelfCorrectionEngine:

    def __init__(
        self,
        path: str = dt_path("data/corrections/corrections.jsonl"),
        create_parent: bool = True,
    ):

        self.path = Path(path)

        if create_parent:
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

    def record_manual_correction(
        self,
        original_belief,
        corrected_belief,
        reason="",
        source="todd",
        supersedes=None,
        record_type="CORRECTION",
    ):
        original_belief = str(original_belief or "").strip()
        corrected_belief = str(corrected_belief or "").strip()
        if not original_belief or not corrected_belief:
            raise ValueError("Both the original and corrected beliefs are required.")

        existing = self.load_corrections()
        if self.read_errors:
            raise RuntimeError(
                "Correction writes are blocked because existing records "
                "could not be read safely. Original data was preserved."
            )

        record = {
            "correction_id": str(uuid.uuid4()),
            "timestamp": self._timestamp(),
            "record_type": record_type,
            "original_belief": original_belief,
            "corrected_belief": corrected_belief,
            "reason": str(reason or "").strip(),
            "source": str(source),
            "supersedes": supersedes,
            "status": "active",
        }
        self._append_record(record)
        return record

    def record_misinterpretation(
        self,
        mistaken_statement,
        corrected_belief,
        source="todd",
    ):
        return self.record_manual_correction(
            original_belief=mistaken_statement,
            corrected_belief=corrected_belief,
            reason="The system misinterpreted the statement.",
            source=source,
            record_type="MISINTERPRETATION",
        )

    def supersede_belief(self, original_belief, corrected_belief, reason="", source="todd"):
        return self.record_manual_correction(
            original_belief=original_belief,
            corrected_belief=corrected_belief,
            reason=reason,
            source=source,
            record_type="BELIEF_SUPERSESSION",
        )

    def _append_record(self, record):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(record, ensure_ascii=False) + "\n"
        fd, temp_path = tempfile.mkstemp(
            dir=str(self.path.parent),
            prefix=".corrections.",
            text=True,
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                if self.path.exists():
                    with self.path.open("rb") as original:
                        fh.write(original.read().decode("utf-8"))
                fh.write(line)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(temp_path, self.path)
        except Exception:
            try:
                os.unlink(temp_path)
            except OSError:
                pass
            raise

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

"""
Scientific hypothesis primitives.

A hypothesis must be distinguishable from an established fact.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
import uuid


@dataclass
class Hypothesis:
    statement: str
    confidence: float = 0.5
    hypothesis_id: str = field(
        default_factory=lambda: str(uuid.uuid4())
    )
    evidence_for: list[str] = field(default_factory=list)
    evidence_against: list[str] = field(default_factory=list)
    predictions: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.confidence = max(
            0.0,
            min(1.0, self.confidence),
        )

    def add_support(self, evidence: str) -> None:
        self.evidence_for.append(evidence)

    def add_counterevidence(self, evidence: str) -> None:
        self.evidence_against.append(evidence)

    def add_prediction(self, prediction: str) -> None:
        self.predictions.append(prediction)

    def to_dict(self) -> dict[str, Any]:
        return {
            "hypothesis_id": self.hypothesis_id,
            "statement": self.statement,
            "confidence": self.confidence,
            "evidence_for": list(self.evidence_for),
            "evidence_against": list(self.evidence_against),
            "predictions": list(self.predictions),
        }

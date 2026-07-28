"""
Evidence primitives.

A source is not automatically evidence.
Evidence must be associated with a claim and assessed
for basic validity characteristics.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
import uuid


@dataclass
class Evidence:
    claim: str
    source: str
    reliability: float
    relevance: float
    directness: float
    evidence_id: str = field(
        default_factory=lambda: str(uuid.uuid4())
    )

    def __post_init__(self) -> None:
        self.reliability = max(
            0.0,
            min(1.0, self.reliability),
        )

        self.relevance = max(
            0.0,
            min(1.0, self.relevance),
        )

        self.directness = max(
            0.0,
            min(1.0, self.directness),
        )

    def validity_score(self) -> float:
        return (
            self.reliability
            * self.relevance
            * self.directness
        )

    def is_strong(self) -> bool:
        return self.validity_score() >= 0.5

    def to_dict(self) -> dict[str, Any]:
        return {
            "evidence_id": self.evidence_id,
            "claim": self.claim,
            "source": self.source,
            "reliability": self.reliability,
            "relevance": self.relevance,
            "directness": self.directness,
            "validity_score": self.validity_score(),
            "is_strong": self.is_strong(),
        }

"""
Epistemic state primitives.

An epistemic state describes the current relationship between
an agent and a knowledge claim or task.

The system explicitly distinguishes different forms of
insufficient knowledge.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any
import uuid


class EpistemicState(str, Enum):
    SUFFICIENT = "sufficient"
    UNKNOWN = "unknown"
    UNCERTAIN = "uncertain"
    CONFLICTED = "conflicted"
    OUTDATED = "outdated"
    INCOMPLETE = "incomplete"
    UNVALIDATED = "unvalidated"
    PERFORMANCE_GAP = "performance_gap"


@dataclass
class EpistemicAssessment:
    subject: str
    state: EpistemicState
    confidence: float
    evidence_count: int = 0
    conflicting_evidence: bool = False
    outdated: bool = False
    incomplete: bool = False
    validated: bool = True
    performance_error: float | None = None
    assessment_id: str = field(
        default_factory=lambda: str(uuid.uuid4())
    )

    def __post_init__(self) -> None:
        self.confidence = max(
            0.0,
            min(1.0, self.confidence),
        )

    def requires_learning(self) -> bool:
        return self.state != EpistemicState.SUFFICIENT

    def to_dict(self) -> dict[str, Any]:
        return {
            "assessment_id": self.assessment_id,
            "subject": self.subject,
            "state": self.state.value,
            "confidence": self.confidence,
            "evidence_count": self.evidence_count,
            "conflicting_evidence": self.conflicting_evidence,
            "outdated": self.outdated,
            "incomplete": self.incomplete,
            "validated": self.validated,
            "performance_error": self.performance_error,
            "requires_learning": self.requires_learning(),
        }

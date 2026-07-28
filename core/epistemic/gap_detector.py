"""
Knowledge gap detection.

A knowledge gap is an insufficiency in the current model that
materially limits reasoning, prediction, decision-making,
or task completion.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from core.epistemic.state import (
    EpistemicAssessment,
    EpistemicState,
)


@dataclass
class KnowledgeGapDetector:
    confidence_threshold: float = 0.5
    performance_error_threshold: float = 0.25

    def assess(
        self,
        subject: str,
        confidence: float,
        evidence_count: int = 0,
        conflicting_evidence: bool = False,
        outdated: bool = False,
        incomplete: bool = False,
        validated: bool = True,
        performance_error: float | None = None,
    ) -> EpistemicAssessment:

        if evidence_count == 0:
            state = EpistemicState.UNKNOWN

        elif conflicting_evidence:
            state = EpistemicState.CONFLICTED

        elif outdated:
            state = EpistemicState.OUTDATED

        elif incomplete:
            state = EpistemicState.INCOMPLETE

        elif not validated:
            state = EpistemicState.UNVALIDATED

        elif (
            performance_error is not None
            and abs(performance_error)
            > self.performance_error_threshold
        ):
            state = EpistemicState.PERFORMANCE_GAP

        elif confidence < self.confidence_threshold:
            state = EpistemicState.UNCERTAIN

        else:
            state = EpistemicState.SUFFICIENT

        return EpistemicAssessment(
            subject=subject,
            state=state,
            confidence=confidence,
            evidence_count=evidence_count,
            conflicting_evidence=conflicting_evidence,
            outdated=outdated,
            incomplete=incomplete,
            validated=validated,
            performance_error=performance_error,
        )

    def assess_from_dict(
        self,
        data: dict[str, Any],
    ) -> EpistemicAssessment:

        return self.assess(
            subject=data["subject"],
            confidence=data.get(
                "confidence",
                0.0,
            ),
            evidence_count=data.get(
                "evidence_count",
                0,
            ),
            conflicting_evidence=data.get(
                "conflicting_evidence",
                False,
            ),
            outdated=data.get(
                "outdated",
                False,
            ),
            incomplete=data.get(
                "incomplete",
                False,
            ),
            validated=data.get(
                "validated",
                True,
            ),
            performance_error=data.get(
                "performance_error",
            ),
        )

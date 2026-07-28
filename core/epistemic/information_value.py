"""
Information value estimation.

This is a simple decision-oriented heuristic.

Value increases when:

- uncertainty is high
- the knowledge gap is important
- resolving the gap could improve decisions

This is not a claim of exact economic value.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class InformationValueEngine:

    def score(
        self,
        confidence: float,
        importance: float,
        decision_impact: float,
    ) -> float:

        confidence = max(
            0.0,
            min(1.0, confidence),
        )

        importance = max(
            0.0,
            min(1.0, importance),
        )

        decision_impact = max(
            0.0,
            min(1.0, decision_impact),
        )

        uncertainty = 1.0 - confidence

        return (
            uncertainty
            * importance
            * decision_impact
        )

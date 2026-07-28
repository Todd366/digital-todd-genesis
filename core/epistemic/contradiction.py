"""
Contradiction detection.

The first version detects direct disagreement between
evidence items concerning the same claim.

It does not attempt sophisticated natural-language inference.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ContradictionResult:
    claim: str
    conflicted: bool
    supporting_sources: list[str]
    opposing_sources: list[str]


class ContradictionEngine:

    def compare(
        self,
        claim: str,
        supporting_sources: list[str],
        opposing_sources: list[str],
    ) -> ContradictionResult:

        conflicted = (
            len(supporting_sources) > 0
            and len(opposing_sources) > 0
        )

        return ContradictionResult(
            claim=claim,
            conflicted=conflicted,
            supporting_sources=list(
                supporting_sources
            ),
            opposing_sources=list(
                opposing_sources
            ),
        )

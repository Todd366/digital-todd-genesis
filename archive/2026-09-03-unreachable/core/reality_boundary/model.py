"""
Reality boundary classification.

Every knowledge claim entering the wider architecture should
eventually be classifiable by epistemic status.
"""

from __future__ import annotations

from enum import Enum


class RealityStatus(str, Enum):
    OBSERVED = "observed"
    VERIFIED = "verified"
    INFERRED = "inferred"
    HYPOTHESISED = "hypothesised"
    PREDICTED = "predicted"
    SIMULATED = "simulated"
    ASSUMED = "assumed"
    UNKNOWN = "unknown"


def classify(status: str) -> RealityStatus:
    normalized = status.strip().lower()

    for candidate in RealityStatus:
        if candidate.value == normalized:
            return candidate

    return RealityStatus.UNKNOWN

"""
Information-theoretic primitives.

These provide simple measures of uncertainty and surprise.
"""

from __future__ import annotations

import math


def entropy(probabilities: list[float]) -> float:
    """
    Shannon entropy in bits.
    """

    total = sum(probabilities)

    if total <= 0:
        raise ValueError(
            "probabilities must have positive total"
        )

    normalized = [
        p / total
        for p in probabilities
        if p > 0
    ]

    return -sum(
        p * math.log2(p)
        for p in normalized
    )


def self_information(
    probability: float,
) -> float:
    """
    Information content of an event in bits.

    Rare events carry more information.
    """

    if probability <= 0:
        raise ValueError(
            "probability must be greater than zero"
        )

    if probability > 1:
        raise ValueError(
            "probability cannot exceed one"
        )

    return -math.log2(probability)

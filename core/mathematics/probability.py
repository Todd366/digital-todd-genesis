"""
Probability primitives.
"""

from __future__ import annotations


def clamp_probability(value: float) -> float:
    return max(
        0.0,
        min(1.0, value),
    )


def bayesian_update(
    prior: float,
    likelihood_if_true: float,
    likelihood_if_false: float,
) -> float:
    """
    P(H|E) =
        P(E|H)P(H)
        -----------------------
        P(E|H)P(H) + P(E|not H)P(not H)
    """

    prior = clamp_probability(prior)

    likelihood_if_true = clamp_probability(
        likelihood_if_true
    )

    likelihood_if_false = clamp_probability(
        likelihood_if_false
    )

    numerator = (
        likelihood_if_true
        * prior
    )

    denominator = numerator + (
        likelihood_if_false
        * (1.0 - prior)
    )

    if denominator == 0:
        return prior

    return numerator / denominator

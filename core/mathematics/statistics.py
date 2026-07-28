"""
Basic statistical primitives.

Designed to remain dependency-free.
"""

from __future__ import annotations

import math
from typing import Iterable


def mean(values: Iterable[float]) -> float:
    values = list(values)

    if not values:
        raise ValueError("mean requires at least one value")

    return sum(values) / len(values)


def variance(
    values: Iterable[float],
    sample: bool = False,
) -> float:
    values = list(values)

    if not values:
        raise ValueError("variance requires at least one value")

    if sample and len(values) < 2:
        raise ValueError(
            "sample variance requires at least two values"
        )

    average = mean(values)
    denominator = len(values) - 1 if sample else len(values)

    return sum(
        (x - average) ** 2
        for x in values
    ) / denominator


def standard_deviation(
    values: Iterable[float],
    sample: bool = False,
) -> float:
    return math.sqrt(
        variance(
            values,
            sample=sample,
        )
    )


def z_score(
    value: float,
    values: Iterable[float],
) -> float:
    values = list(values)
    average = mean(values)
    deviation = standard_deviation(values)

    if deviation == 0:
        return 0.0

    return (value - average) / deviation

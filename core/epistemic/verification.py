"""
Learning verification.

The system does not consider learning successful merely because
new information was stored.

Learning is successful when:

1. relevant knowledge was acquired, and
2. subsequent performance improves.

The verifier compares baseline and post-learning error.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class LearningVerification:
    baseline_error: float
    post_learning_error: float
    improvement: float
    improved: bool
    meaningful: bool

    def to_dict(self) -> dict[str, Any]:
        return {
            "baseline_error": self.baseline_error,
            "post_learning_error": self.post_learning_error,
            "improvement": self.improvement,
            "improved": self.improved,
            "meaningful": self.meaningful,
        }


class LearningVerifier:

    def verify(
        self,
        baseline_error: float,
        post_learning_error: float,
        minimum_improvement: float = 0.05,
    ) -> LearningVerification:

        baseline = abs(baseline_error)
        post = abs(post_learning_error)

        improvement = baseline - post

        improved = improvement > 0

        meaningful = (
            improvement
            >= minimum_improvement
        )

        return LearningVerification(
            baseline_error=baseline,
            post_learning_error=post,
            improvement=improvement,
            improved=improved,
            meaningful=meaningful,
        )

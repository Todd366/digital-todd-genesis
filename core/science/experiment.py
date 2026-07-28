"""
Experiment primitives.

Experiments connect hypotheses to measurable outcomes.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
import uuid


@dataclass
class Experiment:
    name: str
    hypothesis_id: str
    experiment_id: str = field(
        default_factory=lambda: str(uuid.uuid4())
    )
    predictions: list[dict[str, Any]] = field(default_factory=list)
    observations: list[dict[str, Any]] = field(default_factory=list)

    def add_prediction(
        self,
        variable: str,
        expected: float,
        tolerance: float = 0.0,
    ) -> None:
        self.predictions.append(
            {
                "variable": variable,
                "expected": expected,
                "tolerance": tolerance,
            }
        )

    def add_observation(
        self,
        variable: str,
        actual: float,
    ) -> None:
        self.observations.append(
            {
                "variable": variable,
                "actual": actual,
            }
        )

    def compare(self) -> list[dict[str, Any]]:
        results = []

        observation_map = {
            item["variable"]: item["actual"]
            for item in self.observations
        }

        for prediction in self.predictions:
            variable = prediction["variable"]

            if variable not in observation_map:
                results.append(
                    {
                        "variable": variable,
                        "status": "missing_observation",
                    }
                )
                continue

            expected = prediction["expected"]
            actual = observation_map[variable]
            tolerance = prediction["tolerance"]

            error = actual - expected
            absolute_error = abs(error)

            if absolute_error <= tolerance:
                status = "within_tolerance"
            else:
                status = "outside_tolerance"

            results.append(
                {
                    "variable": variable,
                    "expected": expected,
                    "actual": actual,
                    "error": error,
                    "absolute_error": absolute_error,
                    "status": status,
                }
            )

        return results

    def to_dict(self) -> dict[str, Any]:
        return {
            "experiment_id": self.experiment_id,
            "name": self.name,
            "hypothesis_id": self.hypothesis_id,
            "predictions": self.predictions,
            "observations": self.observations,
            "results": self.compare(),
        }

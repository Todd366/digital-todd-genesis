"""
First-generation cognitive cycle.

The cycle intentionally exposes the architecture without pretending
that every stage is already fully intelligent.
"""

from __future__ import annotations

from typing import Any

from .kernel import CognitiveKernel
from .state_machine import CognitiveMode


class CognitiveCycle:
    def __init__(self, kernel: CognitiveKernel | None = None) -> None:
        self.kernel = kernel or CognitiveKernel()

    def run(self, observation: dict[str, Any]) -> dict[str, Any]:
        self.kernel.set_mode(CognitiveMode.OBSERVING)

        observed = self.kernel.emit(
            event_type="cognition.observation",
            source="cognitive_cycle",
            payload=observation,
        )

        self.kernel.set_mode(CognitiveMode.REASONING)

        reasoning = self.kernel.emit(
            event_type="cognition.reasoning_requested",
            source="cognitive_cycle",
            payload={
                "observation_event_id": observed.event_id,
            },
        )

        self.kernel.set_mode(CognitiveMode.REFLECTING)

        reflection = self.kernel.emit(
            event_type="cognition.reflection_requested",
            source="cognitive_cycle",
            payload={
                "reasoning_event_id": reasoning.event_id,
            },
        )

        self.kernel.set_mode(CognitiveMode.IDLE)

        return {
            "observation_event_id": observed.event_id,
            "reasoning_event_id": reasoning.event_id,
            "reflection_event_id": reflection.event_id,
            "final_mode": self.kernel.mode.value,
            "events_processed": len(self.kernel.event_bus.history),
        }

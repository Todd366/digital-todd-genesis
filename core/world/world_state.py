from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
import uuid


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class WorldObservation:
    """
    A single observation about an external domain.

    Observations remain distinguishable from beliefs.
    """

    subject: str
    description: str
    source_type: str
    source_reference: str

    observation_id: str = field(
        default_factory=lambda: str(uuid.uuid4())
    )

    observed_at: str = field(
        default_factory=utc_now
    )

    confidence: float = 0.5

    def __post_init__(self) -> None:
        self.confidence = max(
            0.0,
            min(1.0, self.confidence),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "observation_id": self.observation_id,
            "subject": self.subject,
            "description": self.description,
            "source_type": self.source_type,
            "source_reference": self.source_reference,
            "observed_at": self.observed_at,
            "confidence": self.confidence,
        }


@dataclass
class WorldState:
    """
    Snapshot of Digital Todd's current representation
    of an external domain.
    """

    domain: str

    state_id: str = field(
        default_factory=lambda: str(uuid.uuid4())
    )

    observations: list[WorldObservation] = field(
        default_factory=list
    )

    def add_observation(
        self,
        observation: WorldObservation,
    ) -> None:
        self.observations.append(observation)

    def observation_count(self) -> int:
        return len(self.observations)

    def to_dict(self) -> dict[str, Any]:
        return {
            "state_id": self.state_id,
            "domain": self.domain,
            "observation_count": self.observation_count(),
            "observations": [
                observation.to_dict()
                for observation in self.observations
            ],
        }

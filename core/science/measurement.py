"""
Measurement primitives.

A measurement is not automatically a fact.
It is an observation with a value, unit, uncertainty,
source, and timestamp.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
import uuid


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class Measurement:
    name: str
    value: float
    unit: str
    source: str
    uncertainty: float | None = None
    timestamp: str = field(default_factory=utc_now)
    measurement_id: str = field(
        default_factory=lambda: str(uuid.uuid4())
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "measurement_id": self.measurement_id,
            "name": self.name,
            "value": self.value,
            "unit": self.unit,
            "source": self.source,
            "uncertainty": self.uncertainty,
            "timestamp": self.timestamp,
        }

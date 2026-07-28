from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
import uuid


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class ProvenanceRecord:
    """
    Records the origin and reliability of information.
    """

    source_type: str
    source_reference: str
    acquisition_method: str

    provenance_id: str = field(
        default_factory=lambda: str(uuid.uuid4())
    )

    acquired_at: str = field(
        default_factory=utc_now
    )

    reliability: float | None = None

    notes: str | None = None

    def __post_init__(self) -> None:
        if self.reliability is not None:
            self.reliability = max(
                0.0,
                min(1.0, self.reliability),
            )

    def to_dict(self) -> dict[str, Any]:
        return {
            "provenance_id": self.provenance_id,
            "source_type": self.source_type,
            "source_reference": self.source_reference,
            "acquisition_method": self.acquisition_method,
            "acquired_at": self.acquired_at,
            "reliability": self.reliability,
            "notes": self.notes,
        }

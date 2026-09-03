"""
Cognitive trace primitives.

A trace records the observable path of a cognitive cycle.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
import uuid


@dataclass
class CognitiveTrace:
    trigger: str
    trace_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    started_at: str = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    stages: list[dict[str, Any]] = field(default_factory=list)

    def add_stage(
        self,
        name: str,
        status: str,
        data: dict[str, Any] | None = None,
    ) -> None:
        self.stages.append(
            {
                "name": name,
                "status": status,
                "data": data or {},
            }
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "trace_id": self.trace_id,
            "trigger": self.trigger,
            "started_at": self.started_at,
            "stages": self.stages,
        }

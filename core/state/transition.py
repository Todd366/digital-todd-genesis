from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
import uuid


@dataclass
class StateTransition:
    """
    Represents a change between two state snapshots.
    """

    previous_state_id: str
    new_state_id: str

    transition_id: str = field(
        default_factory=lambda: str(uuid.uuid4())
    )

    changed_dimensions: list[str] = field(
        default_factory=list
    )

    reason: str | None = None

    def add_changed_dimension(
        self,
        dimension: str,
    ) -> None:
        if dimension not in self.changed_dimensions:
            self.changed_dimensions.append(dimension)

    def to_dict(self) -> dict[str, Any]:
        return {
            "transition_id": self.transition_id,
            "previous_state_id": self.previous_state_id,
            "new_state_id": self.new_state_id,
            "changed_dimensions": list(
                self.changed_dimensions
            ),
            "reason": self.reason,
        }

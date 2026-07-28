from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
import uuid


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class StateSnapshot:
    """
    A persistent representation of system state.
    """

    identity_id: str

    state_id: str = field(
        default_factory=lambda: str(uuid.uuid4())
    )

    created_at: str = field(
        default_factory=utc_now
    )

    active_goals: list[str] = field(
        default_factory=list
    )

    known_facts: list[str] = field(
        default_factory=list
    )

    uncertainties: list[str] = field(
        default_factory=list
    )

    active_capabilities: list[str] = field(
        default_factory=list
    )

    world_state_ids: list[str] = field(
        default_factory=list
    )

    previous_state_id: str | None = None

    def add_goal(
        self,
        goal: str,
    ) -> None:
        if goal not in self.active_goals:
            self.active_goals.append(goal)

    def add_known_fact(
        self,
        fact: str,
    ) -> None:
        if fact not in self.known_facts:
            self.known_facts.append(fact)

    def add_uncertainty(
        self,
        uncertainty: str,
    ) -> None:
        if uncertainty not in self.uncertainties:
            self.uncertainties.append(uncertainty)

    def add_capability(
        self,
        capability: str,
    ) -> None:
        if capability not in self.active_capabilities:
            self.active_capabilities.append(capability)

    def attach_world_state(
        self,
        world_state_id: str,
    ) -> None:
        if world_state_id not in self.world_state_ids:
            self.world_state_ids.append(world_state_id)

    def to_dict(self) -> dict[str, Any]:
        return {
            "state_id": self.state_id,
            "identity_id": self.identity_id,
            "created_at": self.created_at,
            "active_goals": list(self.active_goals),
            "known_facts": list(self.known_facts),
            "uncertainties": list(self.uncertainties),
            "active_capabilities": list(self.active_capabilities),
            "world_state_ids": list(self.world_state_ids),
            "previous_state_id": self.previous_state_id,
        }

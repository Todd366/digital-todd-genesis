"""
Initial Digital Todd self-model.

This is an explicit model of system capabilities and limitations,
not a claim of consciousness.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class SelfModel:
    identity: str = "Digital Todd Genesis"
    version: str = "0.5.0"
    capabilities: list[str] = field(default_factory=list)
    limitations: list[str] = field(default_factory=list)
    active_goals: list[str] = field(default_factory=list)

    def add_capability(self, capability: str) -> None:
        if capability not in self.capabilities:
            self.capabilities.append(capability)

    def add_limitation(self, limitation: str) -> None:
        if limitation not in self.limitations:
            self.limitations.append(limitation)

    def add_goal(self, goal: str) -> None:
        if goal not in self.active_goals:
            self.active_goals.append(goal)

    def snapshot(self) -> dict[str, Any]:
        return {
            "identity": self.identity,
            "version": self.version,
            "capabilities": list(self.capabilities),
            "limitations": list(self.limitations),
            "active_goals": list(self.active_goals),
        }

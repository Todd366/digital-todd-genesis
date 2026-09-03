"""
Capability registry.

The registry allows Digital Todd to think in terms of capabilities
rather than hard-coded providers.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class Capability:
    name: str
    description: str
    provider: str
    metadata: dict[str, Any] = field(default_factory=dict)


class CapabilityRegistry:
    def __init__(self) -> None:
        self._capabilities: dict[str, list[Capability]] = {}

    def register(self, capability: Capability) -> None:
        self._capabilities.setdefault(
            capability.name,
            [],
        ).append(capability)

    def find(self, name: str) -> list[Capability]:
        return list(self._capabilities.get(name, []))

    def all(self) -> list[Capability]:
        return [
            capability
            for capabilities in self._capabilities.values()
            for capability in capabilities
        ]

    def summary(self) -> dict[str, Any]:
        return {
            "capability_types": len(self._capabilities),
            "registered_capabilities": len(self.all()),
            "capabilities": sorted(self._capabilities.keys()),
        }

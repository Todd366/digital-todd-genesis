from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
import uuid


@dataclass
class IdentityProfile:
    """
    Stable identity representation.

    The identity_id remains stable across future
    model replacements, upgrades, and capability changes.
    """

    name: str
    identity_type: str
    purpose: str

    identity_id: str = field(
        default_factory=lambda: str(uuid.uuid4())
    )

    version: str = "0.1.0"

    principles: list[str] = field(
        default_factory=list
    )

    capabilities: list[str] = field(
        default_factory=list
    )

    limitations: list[str] = field(
        default_factory=list
    )

    def add_principle(
        self,
        principle: str,
    ) -> None:
        if principle not in self.principles:
            self.principles.append(principle)

    def add_capability(
        self,
        capability: str,
    ) -> None:
        if capability not in self.capabilities:
            self.capabilities.append(capability)

    def add_limitation(
        self,
        limitation: str,
    ) -> None:
        if limitation not in self.limitations:
            self.limitations.append(limitation)

    def to_dict(self) -> dict[str, Any]:
        return {
            "identity_id": self.identity_id,
            "name": self.name,
            "identity_type": self.identity_type,
            "purpose": self.purpose,
            "version": self.version,
            "principles": list(self.principles),
            "capabilities": list(self.capabilities),
            "limitations": list(self.limitations),
        }

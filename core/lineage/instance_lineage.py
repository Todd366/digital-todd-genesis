from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
import uuid


def utc_now() -> str:
    return datetime.now(
        timezone.utc
    ).isoformat()


@dataclass
class InstanceLineage:
    """
    Represents one incarnation of a Genesis identity.

    The Genesis ID remains permanent across incarnations.

    Each new instance receives a new instance_id.

    The parent_instance_id links the new incarnation
    to the instance from which it succeeded.
    """

    genesis_id: str

    instance_id: str = field(
        default_factory=lambda: str(
            uuid.uuid4()
        )
    )

    parent_instance_id: str | None = None

    created_at: str = field(
        default_factory=utc_now
    )

    lineage_depth: int = 0

    def create_successor(
        self,
    ) -> "InstanceLineage":
        """
        Create a new instance belonging to the same
        Genesis lineage.

        The successor receives:

            same genesis_id
            new instance_id
            parent_instance_id = current instance_id
            lineage_depth + 1
        """

        return InstanceLineage(
            genesis_id=self.genesis_id,

            parent_instance_id=(
                self.instance_id
            ),

            lineage_depth=(
                self.lineage_depth + 1
            ),
        )

    def to_dict(
        self,
    ) -> dict[str, Any]:

        return {
            "genesis_id":
                self.genesis_id,

            "instance_id":
                self.instance_id,

            "parent_instance_id":
                self.parent_instance_id,

            "created_at":
                self.created_at,

            "lineage_depth":
                self.lineage_depth,
        }

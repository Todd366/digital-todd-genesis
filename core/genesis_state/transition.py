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
class StateTransition:
    """
    Explicit transition between two Genesis States.

    A transition answers:

        What state did Genesis have before?
        What state does Genesis have now?
        What caused the transition?
        Was learning involved?
    """

    genesis_id: str

    previous_state_id: str

    new_state_id: str

    cause: str

    learning_ids: list[str] = field(
        default_factory=list
    )

    transition_id: str = field(
        default_factory=lambda: str(
            uuid.uuid4()
        )
    )

    created_at: str = field(
        default_factory=utc_now
    )

    def to_dict(
        self,
    ) -> dict[str, Any]:

        return {
            "transition_id":
                self.transition_id,

            "genesis_id":
                self.genesis_id,

            "previous_state_id":
                self.previous_state_id,

            "new_state_id":
                self.new_state_id,

            "cause":
                self.cause,

            "learning_ids":
                list(self.learning_ids),

            "created_at":
                self.created_at,
        }

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any
import hashlib
import json
import uuid


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class GenesisState:
    """
    Integrated persistent representation of Digital Todd Genesis state.

    R19 establishes a formal relationship between:

        genesis identity
        instance identity
        cognitive state
        epistemic state
        learning history
        state lineage

    Identity hierarchy:

        genesis_id
            |
            +-- instance_id
                    |
                    +-- state_id
                            |
                            +-- learning events
    """

    genesis_id: str
    instance_id: str

    state_id: str = field(
        default_factory=lambda: str(uuid.uuid4())
    )

    created_at: str = field(
        default_factory=utc_now
    )

    previous_state_id: str | None = None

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

    epistemic_state: dict[str, Any] = field(
        default_factory=dict
    )

    learning_events: list[dict[str, Any]] = field(
        default_factory=list
    )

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
            self.uncertainties.append(
                uncertainty
            )


    def add_capability(
        self,
        capability: str,
    ) -> None:

        if capability not in self.active_capabilities:
            self.active_capabilities.append(
                capability
            )


    def set_epistemic_state(
        self,
        state: dict[str, Any],
    ) -> None:

        self.epistemic_state = dict(state)


    def add_learning_event(
        self,
        event: dict[str, Any],
    ) -> None:

        self.learning_events.append(
            dict(event)
        )


    def to_dict(
        self,
    ) -> dict[str, Any]:

        return {
            "genesis_id": self.genesis_id,
            "instance_id": self.instance_id,
            "state_id": self.state_id,
            "created_at": self.created_at,
            "previous_state_id": self.previous_state_id,
            "active_goals": list(
                self.active_goals
            ),
            "known_facts": list(
                self.known_facts
            ),
            "uncertainties": list(
                self.uncertainties
            ),
            "active_capabilities": list(
                self.active_capabilities
            ),
            "epistemic_state": dict(
                self.epistemic_state
            ),
            "learning_events": [
                dict(event)
                for event in self.learning_events
            ],
        }


    def fingerprint(
        self,
    ) -> str:
        """
        Create a deterministic fingerprint of the
        complete Genesis State representation.

        The fingerprint is calculated from canonical
        JSON so equivalent state produces equivalent
        fingerprints.
        """

        payload = json.dumps(
            self.to_dict(),
            sort_keys=True,
            separators=(
                ",",
                ":",
            ),
            ensure_ascii=False,
        )

        return hashlib.sha256(
            payload.encode(
                "utf-8"
            )
        ).hexdigest()


    @classmethod
    def from_dict(
        cls,
        data: dict[str, Any],
    ) -> "GenesisState":

        required = [
            "genesis_id",
            "instance_id",
            "state_id",
        ]

        missing = [
            key
            for key in required
            if key not in data
        ]

        if missing:
            raise ValueError(
                "GenesisState missing required fields: "
                + ", ".join(missing)
            )

        return cls(
            genesis_id=data[
                "genesis_id"
            ],
            instance_id=data[
                "instance_id"
            ],
            state_id=data[
                "state_id"
            ],
            created_at=data.get(
                "created_at",
                utc_now(),
            ),
            previous_state_id=data.get(
                "previous_state_id"
            ),
            active_goals=list(
                data.get(
                    "active_goals",
                    [],
                )
            ),
            known_facts=list(
                data.get(
                    "known_facts",
                    [],
                )
            ),
            uncertainties=list(
                data.get(
                    "uncertainties",
                    [],
                )
            ),
            active_capabilities=list(
                data.get(
                    "active_capabilities",
                    [],
                )
            ),
            epistemic_state=dict(
                data.get(
                    "epistemic_state",
                    {},
                )
            ),
            learning_events=[
                dict(event)
                for event in data.get(
                    "learning_events",
                    [],
                )
            ],
        )

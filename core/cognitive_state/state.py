from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Dict, List, Optional
from uuid import uuid4


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class CognitiveState:

    state_id: str = field(
        default_factory=lambda: str(uuid4())
    )

    subject: str = ""

    current_understanding: str = ""

    epistemic_status: str = "unknown"

    confidence: Optional[float] = None

    evidence_ids: List[str] = field(
        default_factory=list
    )

    supporting_claims: List[str] = field(
        default_factory=list
    )

    contradicting_claims: List[str] = field(
        default_factory=list
    )

    unresolved_questions: List[str] = field(
        default_factory=list
    )

    previous_state_id: Optional[str] = None

    revision_count: int = 0

    last_updated: str = field(
        default_factory=utc_now
    )

    metadata: Dict = field(
        default_factory=dict
    )


    def revise(
        self,
        new_understanding: str,
        reason: str,
        confidence: Optional[float] = None,
    ):

        previous_id = self.state_id

        self.previous_state_id = previous_id

        self.state_id = str(uuid4())

        self.current_understanding = (
            new_understanding
        )

        self.confidence = confidence

        self.revision_count += 1

        self.last_updated = utc_now()

        self.metadata[
            "last_revision_reason"
        ] = reason

        return self


    def to_dict(self):

        return asdict(self)

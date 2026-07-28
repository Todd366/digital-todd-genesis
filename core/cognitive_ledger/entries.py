from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class CognitiveEntry:
    """
    The atomic unit of Digital Todd Genesis memory.

    This object records not only what was said or observed,
    but the epistemic status and lifecycle of the information.
    """

    entry_type: str
    content: str

    entry_id: str = field(default_factory=lambda: str(uuid4()))
    created_at: str = field(default_factory=utc_now)

    subject: Optional[str] = None
    context: Optional[str] = None

    source_type: Optional[str] = None
    source_reference: Optional[str] = None

    confidence: Optional[float] = None

    status: str = "active"

    evidence: List[str] = field(default_factory=list)
    relationships: List[str] = field(default_factory=list)

    previous_entry_id: Optional[str] = None

    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CognitiveEntry":
        return cls(**data)

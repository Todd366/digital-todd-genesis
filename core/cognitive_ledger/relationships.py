from __future__ import annotations

from dataclasses import dataclass
from uuid import uuid4


@dataclass
class CognitiveRelationship:
    """
    Represents a typed relationship between two cognitive entries.
    """

    source_id: str
    relationship_type: str
    target_id: str

    relationship_id: str = ""

    def __post_init__(self):
        if not self.relationship_id:
            self.relationship_id = str(uuid4())

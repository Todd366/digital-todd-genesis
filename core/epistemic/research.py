"""
Research task primitives.

Research planning is separated from evidence acquisition.

This prevents the system from treating a question as if
the answer has already been established.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
import uuid


@dataclass
class ResearchTask:
    inquiry_id: str
    question: str
    priority: str
    sources_required: int = 1
    task_id: str = field(
        default_factory=lambda: str(uuid.uuid4())
    )
    status: str = "planned"

    def start(self) -> None:
        self.status = "active"

    def complete(self) -> None:
        self.status = "completed"

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "inquiry_id": self.inquiry_id,
            "question": self.question,
            "priority": self.priority,
            "sources_required": self.sources_required,
            "status": self.status,
        }

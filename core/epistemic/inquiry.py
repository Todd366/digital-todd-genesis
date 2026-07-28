"""
Inquiry generation.

Converts epistemic insufficiency into explicit questions.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
import uuid

from core.epistemic.state import (
    EpistemicAssessment,
    EpistemicState,
)


@dataclass
class Inquiry:
    subject: str
    question: str
    epistemic_state: EpistemicState
    expected_information: str
    inquiry_id: str = field(
        default_factory=lambda: str(uuid.uuid4())
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "inquiry_id": self.inquiry_id,
            "subject": self.subject,
            "question": self.question,
            "epistemic_state": self.epistemic_state.value,
            "expected_information": self.expected_information,
        }


class InquiryGenerator:

    def generate(
        self,
        assessment: EpistemicAssessment,
    ) -> Inquiry:

        state = assessment.state
        subject = assessment.subject

        templates = {
            EpistemicState.UNKNOWN: (
                f"What reliable evidence exists about {subject}?",
                "Foundational evidence",
            ),
            EpistemicState.UNCERTAIN: (
                f"What evidence would increase confidence about {subject}?",
                "Confidence-improving evidence",
            ),
            EpistemicState.CONFLICTED: (
                f"Why do available sources disagree about {subject}?",
                "Conflict resolution evidence",
            ),
            EpistemicState.OUTDATED: (
                f"What is the current state of knowledge about {subject}?",
                "Recent evidence",
            ),
            EpistemicState.INCOMPLETE: (
                f"What important information is missing about {subject}?",
                "Missing information",
            ),
            EpistemicState.UNVALIDATED: (
                f"What evidence could validate the claim about {subject}?",
                "Validation evidence",
            ),
            EpistemicState.PERFORMANCE_GAP: (
                f"What missing knowledge could explain poor performance on {subject}?",
                "Performance-improving evidence",
            ),
        }

        question, expected_information = templates.get(
            state,
            (
                f"Is further investigation necessary for {subject}?",
                "Decision-relevant evidence",
            ),
        )

        return Inquiry(
            subject=subject,
            question=question,
            epistemic_state=state,
            expected_information=expected_information,
        )

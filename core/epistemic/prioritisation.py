"""
Inquiry prioritisation.

Higher-value inquiries should be investigated first.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class PrioritisedInquiry:
    inquiry_id: str
    score: float
    priority: str


class InquiryPrioritiser:

    def prioritise(
        self,
        inquiry_id: str,
        information_value: float,
    ) -> PrioritisedInquiry:

        if information_value >= 0.67:
            priority = "high"

        elif information_value >= 0.34:
            priority = "medium"

        else:
            priority = "low"

        return PrioritisedInquiry(
            inquiry_id=inquiry_id,
            score=information_value,
            priority=priority,
        )

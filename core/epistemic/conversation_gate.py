"""
core/epistemic/conversation_gate.py

Wires the epistemic learning architecture (core/epistemic/learning.py
-- KnowledgeGapDetector, EpistemicAssessment, and now Inquiry /
InformationValueEngine / ResearchTask) into the live response path.
Before tonight, all of this was fully built and 100% disconnected:
no response was ever checked against it, and no record existed of
what Digital Todd actually doesn't know.

Two things happen when a knowledge gap is detected:

1. The response gets an honest, visible confidence disclosure
   instead of silently asserting a claim the evidence doesn't
   support (this part existed already).

2. NEW: a concrete Inquiry is generated -- an actual question,
   not just a confidence number -- scored by InformationValueEngine
   and logged to a local JSONL file. Over time this becomes a real,
   growing record of specific things worth teaching Digital Todd,
   instead of the gap just vanishing the moment the response is
   sent.

Deliberately not wired here: ContradictionEngine. It needs a
reliable way to classify whether a piece of evidence supports or
contradicts a claim, and nothing in this system currently does
that reliably -- faking it with a keyword heuristic would produce
false confidence in something that isn't actually working, so it
stays unwired until there's a real classifier for it.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from core.epistemic.learning import (
    EpistemicAssessment,
    InformationValueEngine,
    Inquiry,
    KnowledgeGapDetector,
    ResearchTask,
)
from core.paths import dt_path

_GAP_DETECTOR = KnowledgeGapDetector()
_VALUE_ENGINE = InformationValueEngine()

_INQUIRY_LOG_PATH = Path(dt_path("data/epistemic/pending_inquiries.jsonl"))

_ALREADY_HEDGED_MARKERS = (
    "is unknown",
    "are unknown",
    "not established",
    "i don't know",
    "i do not know",
    "unclear",
    "no evidence",
    "uncertain",
    "not sure",
    "unverified",
    "insufficient",
    "not enough",
    "cannot confirm",
    "can't confirm",
    "low confidence",
    "identity-boundary correction",
)


def _log_inquiry(inquiry: Inquiry, research: ResearchTask) -> None:
    """
    Best-effort append to a local JSONL log. Fails soft -- a
    logging failure here must never be able to break the
    conversation turn it's recording.
    """

    try:

        _INQUIRY_LOG_PATH.parent.mkdir(
            parents=True, exist_ok=True
        )

        record = {
            "logged_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "inquiry": inquiry.to_dict(),
            "research": research.to_dict(),
        }

        with _INQUIRY_LOG_PATH.open(
            "a", encoding="utf-8"
        ) as f:
            f.write(json.dumps(record) + "\n")

    except Exception:
        pass


def apply_epistemic_gate(
    response_text: str,
    confidence: float,
    subject: str = "conversation_turn",
) -> str:
    """
    Returns response_text unchanged if it's already honest about
    its own uncertainty, or if confidence clears the threshold.
    Otherwise prepends a visible, factual confidence disclosure,
    and logs a scored Inquiry recording what specifically wasn't
    known well enough.
    """

    if not response_text:
        return response_text

    try:
        confidence = float(confidence)
    except (TypeError, ValueError):
        confidence = 0.0

    lowered = response_text.lower()

    if any(marker in lowered for marker in _ALREADY_HEDGED_MARKERS):
        return response_text

    assessment = EpistemicAssessment(
        subject=subject,
        claim=response_text[:200],
        confidence=confidence,
    )

    gap = _GAP_DETECTOR.detect(assessment, threshold=0.7)

    if gap is None:
        return response_text

    try:

        inquiry = Inquiry(
            subject=subject,
            question=(
                f"What is the actual, confirmed answer "
                f"regarding: {subject}?"
            ),
        )

        information_value = _VALUE_ENGINE.calculate(
            assessment, gap
        )

        research = ResearchTask(
            inquiry_id=inquiry.inquiry_id,
            information_value=information_value,
        )

        _log_inquiry(inquiry, research)

    except Exception:
        pass

    return (
        f"[confidence: {confidence:.0%}, below my 70% threshold "
        f"for stating this as settled -- treat it as a tentative "
        f"read, not a confirmed fact] "
        f"{response_text}"
    )

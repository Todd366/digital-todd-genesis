"""
core/epistemic/conversation_gate.py

Wires the epistemic learning architecture (core/epistemic/learning.py
-- KnowledgeGapDetector, EpistemicAssessment) into the live response
path for the first time. Before this, that whole module was fully
built and 100% disconnected: no response was ever checked against
it.

This is deliberately a thin, narrow bridge, not a rewrite of the
response pipeline. It answers one question: given the confidence
score the cognitive workspace already computed for this turn, does
the response text sound more confident than that number justifies?
If so, it gets an honest, visible confidence disclosure instead of
silently asserting a claim the evidence doesn't support.

This is the direct fix for the failure mode observed in testing:
workspace confidence was 0.5 (below the 0.7 threshold), the intent
was classified 'unknown', and the response still asserted "I am
alive" with no hedge at all. That's exactly what
KnowledgeGapDetector.detect() exists to catch.
"""

from __future__ import annotations

from core.epistemic.learning import (
    EpistemicAssessment,
    KnowledgeGapDetector,
)

_GAP_DETECTOR = KnowledgeGapDetector()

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


def apply_epistemic_gate(
    response_text: str,
    confidence: float,
    subject: str = "conversation_turn",
) -> str:
    """
    Returns response_text unchanged if it's already honest about
    its own uncertainty, or if confidence clears the threshold.
    Otherwise prepends a visible, factual confidence disclosure --
    it does not try to rewrite or soften the model's wording, only
    to make the actual confidence level visible instead of hidden.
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

    return (
        f"[confidence: {confidence:.0%}, below my 70% threshold "
        f"for stating this as settled -- treat it as a tentative "
        f"read, not a confirmed fact] "
        f"{response_text}"
    )

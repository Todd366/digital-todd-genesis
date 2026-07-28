"""
Digital Todd Metacognitive Monitor

BUILD 002.4.2

Monitors:

- confidence
- uncertainty
- evidence
- hypotheses
- contradictions
- unresolved questions
- learning state
- epistemic state
- cognitive state

Compatibility:

The monitor accepts either:

1. A CognitiveWorkspace object
2. A serialized workspace dictionary

The result preserves both:

    epistemic_state

and the historical adaptive-learning API:

    cognitive_state

This prevents newer metacognitive capabilities from
breaking existing cognitive subsystems.
"""

from typing import Any, Dict


class MetacognitiveMonitor:

    def __init__(self):

        self.last_evaluation = {}

    def _get(
        self,
        workspace,
        key,
        default=None
    ):

        if isinstance(
            workspace,
            dict
        ):

            return workspace.get(
                key,
                default
            )

        return getattr(
            workspace,
            key,
            default
        )

    def _determine_epistemic_state(
        self,
        confidence,
        uncertainty
    ):

        if confidence >= 0.8:

            return (
                "high_confidence"
            )

        elif confidence >= 0.6:

            return (
                "moderate_confidence"
            )

        elif confidence >= 0.4:

            return (
                "low_confidence"
            )

        return (
            "insufficient_evidence"
        )

    def _determine_cognitive_state(
        self,
        confidence,
        uncertainty,
        evidence_count,
        contradictions,
        internal_questions
    ):

        """
        Determine the broader cognitive state.

        This is intentionally separate from epistemic_state.

        epistemic_state answers:

            How confident is the system
            in what it currently knows?

        cognitive_state answers:

            What is the system's current
            cognitive condition?

        """

        if contradictions:

            return (
                "conflicted"
            )

        if (
            uncertainty >= 0.7
            or confidence <= 0.3
        ):

            return (
                "high_uncertainty"
            )

        if (
            uncertainty >= 0.4
            or confidence < 0.6
        ):

            return (
                "moderate_uncertainty"
            )

        if not evidence_count:

            return (
                "knowledge_gap"
            )

        if internal_questions:

            return (
                "active_inquiry"
            )

        if confidence >= 0.8:

            return (
                "high_confidence"
            )

        return (
            "stable"
        )

    def evaluate(
        self,
        workspace,
        learning_statistics=None
    ):

        evidence = self._get(
            workspace,
            "evidence",
            []
        )

        confidence = self._get(
            workspace,
            "confidence",
            0.0
        )

        uncertainty = self._get(
            workspace,
            "uncertainty",
            1.0
        )

        hypotheses = self._get(
            workspace,
            "hypotheses",
            []
        )

        contradictions = self._get(
            workspace,
            "contradictions",
            []
        )

        internal_questions = self._get(
            workspace,
            "internal_questions",
            []
        )

        evidence_count = len(
            evidence
        )

        strong_evidence = 0

        for item in evidence:

            if not isinstance(
                item,
                dict
            ):

                continue

            item_confidence = item.get(
                "confidence",
                0.0
            )

            if (
                item_confidence
                >= 0.7
            ):

                strong_evidence += 1

        evidence_quality = (

            strong_evidence
            / evidence_count

            if evidence_count
            else 0.0

        )

        has_contradictions = bool(
            contradictions
        )

        needs_inquiry = (

            uncertainty >= 0.4

            or not evidence_count

            or bool(
                internal_questions
            )

            or has_contradictions

        )

        epistemic_state = (
            self._determine_epistemic_state(
                confidence,
                uncertainty
            )
        )

        cognitive_state = (
            self._determine_cognitive_state(
                confidence,
                uncertainty,
                evidence_count,
                contradictions,
                internal_questions
            )
        )

        evaluation = {

            "confidence":
                confidence,

            "uncertainty":
                uncertainty,

            "evidence_count":
                evidence_count,

            "strong_evidence":
                strong_evidence,

            "evidence_quality":
                round(
                    evidence_quality,
                    3
                ),

            "hypothesis_count":
                len(
                    hypotheses
                ),

            "contradiction_count":
                len(
                    contradictions
                ),

            "internal_question_count":
                len(
                    internal_questions
                ),

            # New epistemic classification.

            "epistemic_state":
                epistemic_state,

            # Backward-compatible adaptive
            # learning classification.

            "cognitive_state":
                cognitive_state,

            "needs_inquiry":
                needs_inquiry,

            "needs_correction":
                has_contradictions,

            # Backward-compatible adaptive-learning
            # signal.
            #
            # Learning is required when the system:
            #
            # - has high uncertainty
            # - lacks sufficient evidence
            # - has unresolved internal questions
            # - has contradictions requiring resolution
            # - is operating below a stable confidence level
            #
            # This is intentionally derived from the
            # cognitive state rather than stored separately,
            # preventing duplicate state from drifting.

            "requires_learning":
                (
                    cognitive_state
                    in [
                        "high_uncertainty",
                        "moderate_uncertainty",
                        "knowledge_gap",
                        "active_inquiry",
                        "conflicted"
                    ]
                ),

            "learning_statistics":
                learning_statistics
                or {}
        }

        self.last_evaluation = (
            evaluation
        )

        return evaluation

    def detect_uncertainty(
        self,
        workspace
    ):

        confidence = self._get(
            workspace,
            "confidence",
            0.0
        )

        uncertainty = self._get(
            workspace,
            "uncertainty",
            1.0
        )

        questions = self._get(
            workspace,
            "internal_questions",
            []
        )

        return {

            "uncertain":
                uncertainty >= 0.4,

            "confidence":
                confidence,

            "uncertainty":
                uncertainty,

            "questions":
                questions,

            "question_count":
                len(
                    questions
                )
        }

    def statistics(self):

        return {

            "last_evaluation":
                self.last_evaluation
        }

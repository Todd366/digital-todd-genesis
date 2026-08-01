from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional


def utc_now():
    return datetime.now(
        timezone.utc
    ).isoformat()


class PredictionResolver:

    """
    Resolve predictions against explicit evidence.

    Resolution lifecycle:

        PENDING
           |
           v
        EVALUATE
           |
           +---- unresolved ----> remain PENDING
           |
           v
        RESOLVE
           |
           +---- confirmed ----> reinforce hypothesis
           |
           +---- contradicted -> reduce confidence
           |
           v
        RECORD LEDGER

    Important properties:

    - A prediction can only be resolved once.
    - Unresolved evaluations do not mutate prediction state.
    - Evidence is preserved in the resolution record.
    - Evaluator output is preserved for auditability.
    - Hypothesis confidence is updated only after a
      genuinely resolved prediction.
    """

    VALID_OUTCOMES = {
        "confirmed",
        "contradicted",
    }


    def __init__(
        self,
        predictions,
        hypotheses,
        ledger=None
    ):

        self.predictions = predictions

        self.hypotheses = hypotheses

        self.ledger = ledger

        self.evolution = None


    # ========================================================
    # EVALUATE AND RESOLVE
    # ========================================================

    def evaluate_and_resolve(
        self,
        prediction_id,
        evidence,
        evaluator
    ):

        prediction = self.predictions.get(
            prediction_id
        )


        if prediction is None:

            return {

                "prediction_id":
                    prediction_id,

                "status":
                    "not_found",

                "reason":
                    "Prediction does not exist."

            }


        # ----------------------------------------------------
        # PREVENT DOUBLE RESOLUTION
        # ----------------------------------------------------

        current_status = str(
            prediction.get(
                "status",
                "pending"
            )
        ).lower()


        if current_status in (
            "confirmed",
            "contradicted",
            "resolved"
        ):

            return {

                "prediction_id":
                    prediction_id,

                "status":
                    "already_resolved",

                "outcome":
                    prediction.get(
                        "outcome",
                        current_status
                    ),

                "reason":
                    (
                        "Prediction has already "
                        "been resolved and cannot "
                        "be resolved again."
                    )

            }


        # ----------------------------------------------------
        # EVALUATE
        # ----------------------------------------------------

        evaluation = evaluator.evaluate(
            prediction,
            evidence
        )


        outcome = evaluation.get(
            "outcome",
            "unresolved"
        )


        # ----------------------------------------------------
        # UNRESOLVED
        # ----------------------------------------------------

        if outcome == "unresolved":

            return {

                "prediction_id":
                    prediction_id,

                "status":
                    "unresolved",

                "outcome":
                    "unresolved",

                "reason":
                    evaluation.get(
                        "reason",
                        "Insufficient evidence."
                    ),

                "evaluation":
                    evaluation,

                "evidence":
                    evidence

            }


        # ----------------------------------------------------
        # INVALID OUTCOME
        # ----------------------------------------------------

        if outcome not in self.VALID_OUTCOMES:

            return {

                "prediction_id":
                    prediction_id,

                "status":
                    "invalid_evaluation",

                "reason":
                    (
                        "Evaluator returned an "
                        f"unsupported outcome: {outcome}"
                    ),

                "evaluation":
                    evaluation,

                "evidence":
                    evidence

            }


        # ----------------------------------------------------
        # RESOLVE
        # ----------------------------------------------------

        return self.resolve(

            prediction_id,

            outcome,

            notes=evaluation.get(
                "reason"
            ),

            evidence=evidence,

            evaluation=evaluation

        )


    # ========================================================
    # RESOLVE
    # ========================================================

    def resolve(
        self,
        prediction_id,
        outcome,
        notes=None,
        evidence=None,
        evaluation=None
    ):

        prediction = self.predictions.get(
            prediction_id
        )


        if prediction is None:

            return None


        # ----------------------------------------------------
        # VALIDATE OUTCOME
        # ----------------------------------------------------

        if outcome not in self.VALID_OUTCOMES:

            return {

                "prediction_id":
                    prediction_id,

                "status":
                    "invalid_outcome",

                "reason":
                    (
                        "Predictions can only be "
                        "resolved as confirmed "
                        "or contradicted."
                    )

            }


        # ----------------------------------------------------
        # PREVENT DOUBLE RESOLUTION
        # ----------------------------------------------------

        current_status = str(
            prediction.get(
                "status",
                "pending"
            )
        ).lower()


        if current_status in (
            "confirmed",
            "contradicted",
            "resolved"
        ):

            return {

                "prediction_id":
                    prediction_id,

                "status":
                    "already_resolved",

                "outcome":
                    prediction.get(
                        "outcome",
                        current_status
                    ),

                "reason":
                    (
                        "Prediction has already "
                        "been resolved."
                    )

            }


        # ----------------------------------------------------
        # CAPTURE PREDICTION CONFIDENCE BEFORE RESOLUTION
        # ----------------------------------------------------

        prediction_confidence_before = float(
            prediction.get(
                "confidence",
                0.0
            )
        )


        # ----------------------------------------------------
        # RESOLVE PERSISTED PREDICTION
        # ----------------------------------------------------

        resolved = self.predictions.resolve(

            prediction_id,

            outcome,

            resolution_notes=notes,

            resolution_evidence=evidence,

            evaluation=evaluation,

            resolution_audit_timestamp=utc_now()

        )


        if resolved is None:

            return None


        # PredictionEngine updates prediction confidence
        # during resolution. Preserve both states separately.

        prediction_confidence_after = float(
            resolved.get(
                "confidence",
                prediction_confidence_before
            )
        )


        # ----------------------------------------------------
        # ATTACH AUDIT INFORMATION
        # ----------------------------------------------------

        if evidence is not None:

            resolved[
                "resolution_evidence"
            ] = evidence


        if evaluation is not None:

            resolved[
                "evaluation"
            ] = evaluation


        resolved[
            "resolved_at"
        ] = utc_now()


        # ----------------------------------------------------
        # HYPOTHESIS UPDATE
        # ----------------------------------------------------

        hypothesis_id = prediction.get(
            "hypothesis_id"
        )


        hypothesis_before = (
            self.hypotheses.get(
                hypothesis_id
            )
            if hypothesis_id
            else None
        )


        hypothesis_confidence_before = (

            hypothesis_before.get(
                "confidence",
                0.30
            )

            if hypothesis_before

            else None

        )


        hypothesis_confidence_after = (
            hypothesis_confidence_before
        )


        if outcome == "confirmed":

            updated_hypothesis = (
                self.hypotheses.reinforce(

                    hypothesis_id,

                    evidence_strength=0.05,

                    reason=(
                        "prediction confirmed"
                    )

                )
            )


            if updated_hypothesis:

                hypothesis_confidence_after = (
                    updated_hypothesis.get(
                        "confidence"
                    )
                )


            if self.evolution:

                self.evolution.record(

                    hypothesis_id,

                    "prediction_confirmed",

                    0.05,

                    "prediction confirmed"

                )


        elif outcome == "contradicted":

            if hypothesis_before:

                updated_hypothesis = (
                    self.hypotheses.update_confidence(

                        hypothesis_id,

                        max(

                            0.0,

                            hypothesis_confidence_before
                            - 0.10

                        ),

                        "prediction contradicted"

                    )
                )


                if updated_hypothesis:

                    hypothesis_confidence_after = (
                        updated_hypothesis.get(
                            "confidence"
                        )
                    )


            if self.evolution:

                self.evolution.record(

                    hypothesis_id,

                    "prediction_contradicted",

                    -0.10,

                    "prediction contradicted"

                )


        # ----------------------------------------------------
        # UPDATE RESOLUTION RECORD
        # ----------------------------------------------------

        resolved[
            "prediction_confidence_before"
        ] = prediction_confidence_before


        resolved[
            "prediction_confidence_after"
        ] = prediction_confidence_after


        resolved[
            "hypothesis_confidence_before"
        ] = hypothesis_confidence_before


        resolved[
            "hypothesis_confidence_after"
        ] = hypothesis_confidence_after


        # The ledger consumes the generic confidence fields
        # as prediction confidence, never hypothesis confidence.

        resolved[
            "confidence"
        ] = prediction_confidence_before


        resolved[
            "confidence_after"
        ] = prediction_confidence_after


        # ----------------------------------------------------
        # PERSIST LEDGER ENTRY
        # ----------------------------------------------------

        ledger_entry = None


        if self.ledger:

            ledger_entry = self.ledger.record(

                resolved,

                outcome

            )


        # ----------------------------------------------------
        # RETURN COMPLETE AUDIT RESULT
        # ----------------------------------------------------

        return {

            "prediction":
                resolved,

            "outcome":
                outcome,

            "evidence":
                evidence,

            "evaluation":
                evaluation,

            "prediction_confidence_before":
                prediction_confidence_before,

            "prediction_confidence_after":
                prediction_confidence_after,

            "hypothesis_confidence_before":
                hypothesis_confidence_before,

            "hypothesis_confidence_after":
                hypothesis_confidence_after,

            "ledger":
                ledger_entry,

            "resolved_at":
                resolved.get(
                    "resolved_at"
                )

        }

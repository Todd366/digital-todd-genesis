from __future__ import annotations

from typing import Any, Dict


class PredictionEvaluator:

    """
    Evaluate prediction outcomes against explicit evidence.

    Epistemic rule:

    The evaluator must not infer confirmation merely because
    evidence contains semantically positive words.

    A prediction can only be resolved when the evidence provides
    an explicit outcome signal.

    Supported structured evidence:

        {
            "outcome": "confirmed",
            "reason": "...",
            "metrics": {...}
        }

    or:

        {
            "outcome": "contradicted",
            "reason": "...",
            "metrics": {...}
        }

    or:

        {
            "outcome": "unresolved",
            "reason": "..."
        }

    Plain text evidence is intentionally conservative.
    Without an explicit outcome marker it remains unresolved.
    """

    VALID_OUTCOMES = {
        "confirmed",
        "contradicted",
        "unresolved",
    }


    def evaluate(
        self,
        prediction: Dict[str, Any],
        evidence: Any,
    ) -> Dict[str, Any]:

        prediction_text = str(
            prediction.get(
                "prediction",
                ""
            )
        )


        # ====================================================
        # STRUCTURED EVIDENCE
        # ====================================================

        if isinstance(
            evidence,
            dict
        ):

            outcome = str(
                evidence.get(
                    "outcome",
                    "unresolved"
                )
            ).strip().lower()


            if outcome not in self.VALID_OUTCOMES:

                return self._unresolved(
                    prediction_text,
                    (
                        "Invalid evidence outcome. "
                        "Expected confirmed, contradicted, "
                        "or unresolved."
                    ),
                    evidence
                )


            reason = str(
                evidence.get(
                    "reason",
                    ""
                )
            ).strip()


            if not reason:

                reason = (
                    "Outcome supplied by structured "
                    "evaluation evidence."
                )


            result = {

                "outcome":
                    outcome,

                "reason":
                    reason,

                "prediction":
                    prediction_text,

                "evidence":
                    evidence,

                "evaluation_method":
                    "structured_evidence"

            }


            # Preserve optional quantitative data.

            if "metrics" in evidence:

                result[
                    "metrics"
                ] = evidence[
                    "metrics"
                ]


            return result


        # ====================================================
        # TEXT EVIDENCE
        # ====================================================

        if isinstance(
            evidence,
            str
        ):

            evidence_text = (
                evidence
                .strip()
            )


            if not evidence_text:

                return self._unresolved(
                    prediction_text,
                    "No evidence was supplied.",
                    evidence
                )


            normalized = (
                evidence_text
                .lower()
            )


            # Explicit resolution markers only.
            #
            # These are intentionally narrow.
            # Words such as "improvement" or "better"
            # are NOT sufficient by themselves.

            confirmed_markers = (

                "outcome: confirmed",

                "result: confirmed",

                "status: confirmed",

                "[confirmed]",

            )


            contradicted_markers = (

                "outcome: contradicted",

                "result: contradicted",

                "status: contradicted",

                "[contradicted]",

            )


            if any(
                marker in normalized
                for marker in confirmed_markers
            ):

                return {

                    "outcome":
                        "confirmed",

                    "reason":
                        (
                            "Evidence explicitly "
                            "marked the prediction "
                            "as confirmed."
                        ),

                    "prediction":
                        prediction_text,

                    "evidence":
                        evidence_text,

                    "evaluation_method":
                        "explicit_text_marker"

                }


            if any(
                marker in normalized
                for marker in contradicted_markers
            ):

                return {

                    "outcome":
                        "contradicted",

                    "reason":
                        (
                            "Evidence explicitly "
                            "marked the prediction "
                            "as contradicted."
                        ),

                    "prediction":
                        prediction_text,

                    "evidence":
                        evidence_text,

                    "evaluation_method":
                        "explicit_text_marker"

                }


            return self._unresolved(

                prediction_text,

                (
                    "Evidence does not contain "
                    "an explicit prediction outcome. "
                    "Keyword overlap is insufficient "
                    "for resolution."
                ),

                evidence_text

            )


        # ====================================================
        # UNSUPPORTED EVIDENCE TYPE
        # ====================================================

        return self._unresolved(

            prediction_text,

            (
                "Unsupported evidence type. "
                "Provide structured evidence or "
                "explicitly marked text evidence."
            ),

            evidence

        )


    # ========================================================
    # UNRESOLVED RESULT
    # ========================================================

    def _unresolved(
        self,
        prediction,
        reason,
        evidence
    ):

        return {

            "outcome":
                "unresolved",

            "reason":
                reason,

            "prediction":
                prediction,

            "evidence":
                evidence,

            "evaluation_method":
                "conservative_evaluation"

        }

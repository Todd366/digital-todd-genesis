"""
Digital Todd Grounded Reasoning Engine v0.9

Answers the core metacognitive questions:

1. What do I know?
2. Why do I know it?
3. How strong is the evidence?
4. What conflicts with it?
5. What remains uncertain?

The engine separates:

FACT
GOAL
OBSERVATION
HYPOTHESIS
UNKNOWN
"""

from typing import Any, Dict, List

from core.evidence.evidence_engine import (
    EvidenceEngine
)

from core.contradiction.contradiction_engine import (
    ContradictionEngine
)


class GroundedReasoningEngine:

    def __init__(self):

        self.evidence_engine = (
            EvidenceEngine()
        )

        self.contradiction_engine = (
            ContradictionEngine()
        )

    def classify_claim(
        self,
        claim
    ):

        relation = (
            claim.get(
                "relation",
                claim.get(
                    "predicate",
                    ""
                )
            )
            .lower()
        )

        if relation in {

            "goal",

            "intended_to_be",

            "intended_capability"

        }:

            return "GOAL"

        if relation in {

            "is",

            "identity",

            "building",

            "created_by",

            "has_capability"

        }:

            return "FACT"

        if relation in {

            "observed",

            "associated_with"

        }:

            return "OBSERVATION"

        return "HYPOTHESIS"

    def build_claim(
        self,
        subject,
        relation,
        object_,
        confidence,
        source,
        provenance=None
    ):

        claim = {

            "subject":
                subject,

            "relation":
                relation,

            "object":
                object_,

            "confidence":
                confidence,

            "source":
                source,

            "provenance":
                provenance
        }

        claim[
            "classification"
        ] = self.classify_claim(
            claim
        )

        return claim

    def explain_claim(
        self,
        claim
    ):

        classification = (
            claim.get(
                "classification",
                "UNKNOWN"
            )
        )

        source = (
            claim.get(
                "source",
                "unknown"
            )
        )

        confidence = float(
            claim.get(
                "confidence",
                0.0
            )
        )

        return {

            "claim":
                claim,

            "classification":
                classification,

            "why_believed":
                (
                    f"Supported by "
                    f"{source}."
                ),

            "confidence":
                confidence,

            "uncertainty":
                round(
                    1.0 - confidence,
                    3
                )
        }

    def evaluate_claims(
        self,
        claims: List[Dict[str, Any]]
    ):

        contradictions = (
            self.contradiction_engine.find(
                claims
            )
        )

        evaluated = []

        for claim in claims:

            evidence = (
                self.evidence_engine
                .build_evidence(

                    source=claim.get(
                        "source",
                        "unknown"
                    ),

                    content=claim,

                    confidence=claim.get(
                        "confidence",
                        0.5
                    ),

                    explicitness=claim.get(
                        "explicitness",
                        1.0
                    ),

                    repetition=claim.get(
                        "repetition",
                        1
                    ),

                    provenance=claim.get(
                        "provenance"
                    )
                )
            )

            item = dict(
                claim
            )

            item[
                "support_score"
            ] = evidence[
                "support_score"
            ]

            evaluated.append(
                item
            )

        return {

            "claims":
                evaluated,

            "contradictions":
                contradictions
        }

    def answer_knowledge_query(
        self,
        subject,
        claims
    ):

        relevant = [

            claim

            for claim
            in claims

            if (
                subject.lower()
                in str(
                    claim.get(
                        "subject",
                        ""
                    )
                ).lower()
                or
                subject.lower()
                in str(
                    claim.get(
                        "object",
                        ""
                    )
                ).lower()
            )

        ]

        evaluated = (
            self.evaluate_claims(
                relevant
            )
        )

        return evaluated

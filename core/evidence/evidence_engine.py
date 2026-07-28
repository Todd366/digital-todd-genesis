"""
Digital Todd Evidence Engine v0.9

Evaluates evidence using:

- source reliability
- explicitness
- confidence
- repetition
- recency
- provenance

The engine does not decide truth absolutely.
It calculates grounded support for a claim.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List


class EvidenceEngine:

    SOURCE_WEIGHTS = {

        "explicit_user_statement":
            0.95,

        "user_goal":
            0.90,

        "user_input":
            0.85,

        "knowledge_graph":
            0.80,

        "episodic_memory":
            0.65,

        "inference":
            0.50,

        "hypothesis":
            0.30,

        "unknown":
            0.20
    }

    def timestamp(self):

        return datetime.now(
            timezone.utc
        ).isoformat()

    def evaluate(
        self,
        evidence: Dict[str, Any]
    ):

        source = evidence.get(
            "source",
            "unknown"
        )

        source_weight = (
            self.SOURCE_WEIGHTS.get(
                source,
                self.SOURCE_WEIGHTS[
                    "unknown"
                ]
            )
        )

        explicitness = float(
            evidence.get(
                "explicitness",
                1.0
            )
        )

        confidence = float(
            evidence.get(
                "confidence",
                0.5
            )
        )

        repetition = min(
            int(
                evidence.get(
                    "repetition",
                    1
                )
            ),
            5
        )

        repetition_bonus = min(
            repetition * 0.03,
            0.15
        )

        score = (

            source_weight
            * 0.40

            + explicitness
            * 0.25

            + confidence
            * 0.25

            + repetition_bonus
            * 0.10
        )

        return round(
            min(
                score,
                0.99
            ),
            3
        )

    def build_evidence(
        self,
        source,
        content,
        confidence=0.5,
        explicitness=1.0,
        repetition=1,
        provenance=None
    ):

        evidence = {

            "source":
                source,

            "content":
                content,

            "confidence":
                confidence,

            "explicitness":
                explicitness,

            "repetition":
                repetition,

            "provenance":
                provenance,

            "timestamp":
                self.timestamp()
        }

        evidence[
            "support_score"
        ] = self.evaluate(
            evidence
        )

        return evidence

    def rank(
        self,
        evidence_list: List[Dict[str, Any]]
    ):

        return sorted(
            evidence_list,
            key=lambda item:
                item.get(
                    "support_score",
                    0
                ),
            reverse=True
        )

    def aggregate(
        self,
        evidence_list
    ):

        if not evidence_list:

            return 0.0

        ranked = self.rank(
            evidence_list
        )

        strongest = ranked[
            :5
        ]

        total = sum(

            item.get(
                "support_score",
                0
            )

            for item in strongest

        )

        return round(
            min(
                total
                / max(
                    len(strongest),
                    1
                )
                + min(
                    len(evidence_list)
                    * 0.03,
                    0.15
                ),
                0.99
            ),
            3
        )

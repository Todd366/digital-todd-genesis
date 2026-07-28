"""
Digital Todd Contradiction Engine v0.9

Detects conflicts between structured claims.

Example:

Todd -> building -> Digital Todd Genesis

versus:

Todd -> not_building -> Digital Todd Genesis

The engine does not automatically delete either claim.
It marks the conflict for reasoning and resolution.
"""

from typing import Any, Dict, List


class ContradictionEngine:

    OPPOSITES = {

        "is":
            "is_not",

        "is_not":
            "is",

        "building":
            "not_building",

        "not_building":
            "building",

        "goal":
            "abandoned_goal",

        "abandoned_goal":
            "goal",

        "intended_to_be":
            "not_intended_to_be",

        "not_intended_to_be":
            "intended_to_be",

        "supports":
            "contradicts",

        "contradicts":
            "supports"
    }

    def normalize(
        self,
        claim
    ):

        return {

            "subject":
                str(
                    claim.get(
                        "subject",
                        ""
                    )
                ).lower().strip(),

            "relation":
                str(
                    claim.get(
                        "relation",
                        claim.get(
                            "predicate",
                            ""
                        )
                    )
                ).lower().strip(),

            "object":
                str(
                    claim.get(
                        "object",
                        claim.get(
                            "value",
                            ""
                        )
                    )
                ).lower().strip()
        }

    def is_contradiction(
        self,
        first,
        second
    ):

        a = self.normalize(
            first
        )

        b = self.normalize(
            second
        )

        if (
            a["subject"]
            != b["subject"]
        ):

            return False

        if (
            a["object"]
            != b["object"]
        ):

            return False

        opposite = (
            self.OPPOSITES.get(
                a["relation"]
            )
        )

        return (
            opposite
            == b["relation"]
        )

    def find(
        self,
        claims: List[Dict[str, Any]]
    ):

        contradictions = []

        for index, first in enumerate(
            claims
        ):

            for second in claims[
                index + 1:
            ]:

                if self.is_contradiction(
                    first,
                    second
                ):

                    contradictions.append({

                        "claim_a":
                            first,

                        "claim_b":
                            second,

                        "type":
                            "direct_relation_conflict",

                        "severity":
                            "high"
                    })

        return contradictions

    def resolve(
        self,
        contradiction
    ):

        claim_a = (
            contradiction[
                "claim_a"
            ]
        )

        claim_b = (
            contradiction[
                "claim_b"
            ]
        )

        confidence_a = float(
            claim_a.get(
                "confidence",
                0.5
            )
        )

        confidence_b = float(
            claim_b.get(
                "confidence",
                0.5
            )
        )

        if confidence_a > confidence_b:

            winner = claim_a
            loser = claim_b

        elif confidence_b > confidence_a:

            winner = claim_b
            loser = claim_a

        else:

            winner = None
            loser = None

        return {

            "resolved":
                winner is not None,

            "winner":
                winner,

            "loser":
                loser,

            "requires_human_review":
                winner is None
        }

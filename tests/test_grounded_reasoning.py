import tempfile
import unittest

from core.evidence.evidence_engine import (
    EvidenceEngine
)

from core.contradiction.contradiction_engine import (
    ContradictionEngine
)

from core.goals.goal_memory import (
    GoalMemory
)

from core.reasoning.grounded_reasoning import (
    GroundedReasoningEngine
)


class TestGroundedReasoning(unittest.TestCase):

    def test_explicit_user_evidence_is_strong(self):

        engine = EvidenceEngine()

        evidence = (
            engine.build_evidence(

                source=(
                    "explicit_user_statement"
                ),

                content=(
                    "My name is Todd."
                ),

                confidence=0.95,

                explicitness=1.0

            )
        )

        self.assertGreater(
            evidence[
                "support_score"
            ],
            0.70
        )

    def test_contradiction_detection(self):

        engine = (
            ContradictionEngine()
        )

        claims = [

            {

                "subject":
                    "Digital Todd",

                "relation":
                    "building",

                "object":
                    "Digital Todd Genesis",

                "confidence":
                    0.95

            },

            {

                "subject":
                    "Digital Todd",

                "relation":
                    "not_building",

                "object":
                    "Digital Todd Genesis",

                "confidence":
                    0.30

            }

        ]

        contradictions = (
            engine.find(
                claims
            )
        )

        self.assertEqual(
            len(
                contradictions
            ),
            1
        )

    def test_goal_persists(self):

        with tempfile.TemporaryDirectory() as tmp:

            goals = GoalMemory(

                f"{tmp}/goals.json"

            )

            goals.add_goal(

                "Build Digital Todd",

                source="user_goal",

                confidence=0.95

            )

            goals2 = GoalMemory(

                f"{tmp}/goals.json"

            )

            active = (
                goals2.active_goals()
            )

            self.assertEqual(
                len(active),
                1
            )

            self.assertEqual(

                active[0][
                    "description"
                ],

                "Build Digital Todd"

            )

    def test_claim_classification(self):

        engine = (
            GroundedReasoningEngine()
        )

        fact = engine.build_claim(

            "Todd",

            "is",

            "creator",

            0.95,

            "explicit_user_statement"

        )

        goal = engine.build_claim(

            "Digital Todd",

            "goal",

            "learning",

            0.90,

            "user_goal"

        )

        self.assertEqual(

            fact[
                "classification"
            ],

            "FACT"

        )

        self.assertEqual(

            goal[
                "classification"
            ],

            "GOAL"

        )


if __name__ == "__main__":

    unittest.main(
        verbosity=2
    )

import unittest

from core.metacognition.monitor import (
    MetacognitiveMonitor
)

from core.cognitive_os.workspace.cognitive_workspace import (
    CognitiveWorkspace
)


class TestAdaptiveLearningCompatibility(
    unittest.TestCase
):

    def test_high_uncertainty_requires_learning(
        self
    ):

        workspace = CognitiveWorkspace(

            cycle_id="high-uncertainty",

            input_text=(
                "Unknown question"
            )
        )

        workspace.confidence = 0.2

        workspace.uncertainty = 0.8

        monitor = (
            MetacognitiveMonitor()
        )

        result = monitor.evaluate(

            workspace,

            {

                "learning_cycles":
                    1,

                "unresolved_questions":
                    1,

                "prediction_accuracy":
                    None
            }
        )

        self.assertEqual(

            result[
                "cognitive_state"
            ],

            "high_uncertainty"
        )

        self.assertTrue(

            result[
                "requires_learning"
            ]
        )


    def test_stable_high_confidence_does_not_require_learning(
        self
    ):

        workspace = CognitiveWorkspace(

            cycle_id="stable",

            input_text=(
                "Known fact"
            ),

            confidence=0.9,

            uncertainty=0.1
        )

        workspace.add_evidence(

            "test",

            "Strong evidence",

            0.95
        )

        monitor = (
            MetacognitiveMonitor()
        )

        result = monitor.evaluate(
            workspace
        )

        self.assertEqual(

            result[
                "cognitive_state"
            ],

            "high_confidence"
        )

        self.assertFalse(

            result[
                "requires_learning"
            ]
        )


    def test_conflicted_state_requires_learning(
        self
    ):

        workspace = CognitiveWorkspace(

            cycle_id="conflicted",

            input_text=(
                "Contradictory information"
            ),

            confidence=0.5,

            uncertainty=0.5
        )

        workspace.contradictions.append(

            {

                "claim_a":
                    "A",

                "claim_b":
                    "Not A"
            }
        )

        monitor = (
            MetacognitiveMonitor()
        )

        result = monitor.evaluate(
            workspace
        )

        self.assertEqual(

            result[
                "cognitive_state"
            ],

            "conflicted"
        )

        self.assertTrue(

            result[
                "requires_learning"
            ]
        )


    def test_backward_compatibility_fields_exist(
        self
    ):

        workspace = CognitiveWorkspace(

            cycle_id="compatibility",

            input_text=(
                "Compatibility test"
            )
        )

        monitor = (
            MetacognitiveMonitor()
        )

        result = monitor.evaluate(
            workspace
        )

        required_fields = [

            "epistemic_state",

            "cognitive_state",

            "needs_inquiry",

            "needs_correction",

            "requires_learning",

            "learning_statistics"

        ]

        for field in required_fields:

            self.assertIn(

                field,

                result
            )


if __name__ == "__main__":

    unittest.main(
        verbosity=2
    )

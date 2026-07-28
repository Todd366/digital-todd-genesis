import unittest

from core.metacognition.monitor import (
    MetacognitiveMonitor
)

from core.cognitive_os.workspace.cognitive_workspace import (
    CognitiveWorkspace
)


class TestMetacognitiveIntegration(
    unittest.TestCase
):

    def test_monitor_accepts_workspace_object(
        self
    ):

        workspace = CognitiveWorkspace(

            cycle_id="test-object",

            input_text=(
                "What do you know?"
            ),

            confidence=0.8,

            uncertainty=0.2
        )

        workspace.add_evidence(

            "test",

            "Known evidence",

            0.9
        )

        monitor = (
            MetacognitiveMonitor()
        )

        result = monitor.evaluate(
            workspace
        )

        self.assertEqual(
            result[
                "evidence_count"
            ],
            1
        )

        self.assertEqual(
            result[
                "epistemic_state"
            ],
            "high_confidence"
        )

        self.assertIn(
            "cognitive_state",
            result
        )

    def test_monitor_accepts_workspace_dict(
        self
    ):

        workspace = {

            "confidence":
                0.8,

            "uncertainty":
                0.2,

            "evidence": [

                {

                    "source":
                        "test",

                    "content":
                        "Known evidence",

                    "confidence":
                        0.9
                }

            ],

            "hypotheses": [],

            "contradictions": [],

            "internal_questions": []
        }

        monitor = (
            MetacognitiveMonitor()
        )

        result = monitor.evaluate(
            workspace
        )

        self.assertEqual(
            result[
                "evidence_count"
            ],
            1
        )

        self.assertFalse(
            result[
                "needs_inquiry"
            ]
        )

        self.assertIn(
            "epistemic_state",
            result
        )

        self.assertIn(
            "cognitive_state",
            result
        )

    def test_uncertainty_detection(
        self
    ):

        workspace = {

            "confidence":
                0.25,

            "uncertainty":
                0.75,

            "evidence": [],

            "hypotheses": [],

            "contradictions": [],

            "internal_questions": [

                "What do I still not know?"
            ]
        }

        monitor = (
            MetacognitiveMonitor()
        )

        result = (
            monitor.detect_uncertainty(
                workspace
            )
        )

        self.assertTrue(
            result[
                "uncertain"
            ]
        )

        self.assertEqual(
            result[
                "question_count"
            ],
            1
        )

    def test_high_uncertainty_cognitive_state(
        self
    ):

        workspace = CognitiveWorkspace(

            cycle_id="test-uncertainty",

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

        self.assertEqual(

            result[
                "epistemic_state"
            ],

            "insufficient_evidence"
        )

        self.assertTrue(

            result[
                "needs_inquiry"
            ]
        )


if __name__ == "__main__":

    unittest.main(
        verbosity=2
    )

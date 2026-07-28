import tempfile
import unittest

from core.learning.adaptive_learning import (
    AdaptiveLearningEngine
)

from core.self_correction.correction_engine import (
    SelfCorrectionEngine
)

from core.metacognition.monitor import (
    MetacognitiveMonitor
)

from core.cognitive_os.workspace.cognitive_workspace import (
    CognitiveWorkspace
)


class TestAdaptiveLearning(unittest.TestCase):

    def test_learning_cycle_persists(self):

        with tempfile.TemporaryDirectory() as tmp:

            engine = AdaptiveLearningEngine(
                f"{tmp}/learning.json"
            )

            engine.record_learning_cycle(

                cycle_id="cycle-1",

                concepts=[
                    "cognition",
                    "learning"
                ],

                confidence=0.8,

                uncertainty=0.2
            )

            engine2 = AdaptiveLearningEngine(
                f"{tmp}/learning.json"
            )

            self.assertEqual(

                engine2.state[
                    "learning_cycles"
                ],

                1
            )

            self.assertIn(

                "cognition",

                engine2.state[
                    "concept_learning"
                ]
            )


    def test_unresolved_question(self):

        with tempfile.TemporaryDirectory() as tmp:

            engine = AdaptiveLearningEngine(
                f"{tmp}/learning.json"
            )

            engine.add_unresolved_question(

                "What is consciousness?",

                "cycle-1"
            )

            questions = (

                engine.state[
                    "unresolved_questions"
                ]

            )

            self.assertEqual(

                len(
                    questions
                ),

                1
            )


    def test_prediction_evaluation(self):

        with tempfile.TemporaryDirectory() as tmp:

            engine = AdaptiveLearningEngine(
                f"{tmp}/learning.json"
            )

            engine.record_prediction(

                "prediction-1",

                "The system will learn.",

                0.7
            )

            engine.evaluate_prediction(

                "prediction-1",

                True,

                "Observed successful learning."
            )

            self.assertEqual(

                engine.state[
                    "successful_predictions"
                ],

                1
            )

            self.assertEqual(

                engine.get_learning_accuracy(),

                1.0
            )


    def test_correction_persists(self):

        with tempfile.TemporaryDirectory() as tmp:

            engine = SelfCorrectionEngine(
                f"{tmp}/corrections.jsonl"
            )

            engine.record_correction(

                "cycle-1",

                "Old belief",

                "New belief",

                "Contradictory evidence",

                0.8,

                0.4
            )

            corrections = (
                engine.load_corrections()
            )

            self.assertEqual(

                len(
                    corrections
                ),

                1
            )


    def test_metacognition_detects_uncertainty(self):

        workspace = CognitiveWorkspace(

            cycle_id="test",

            input_text="Unknown question"
        )

        workspace.confidence = 0.2

        workspace.uncertainty = 0.8

        monitor = MetacognitiveMonitor()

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


if __name__ == "__main__":

    unittest.main(
        verbosity=2
    )

import tempfile
import unittest
import json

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
    def test_manual_correction_preserves_original_and_is_queryable(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine = SelfCorrectionEngine(f"{tmp}/corrections.jsonl")
            record = engine.record_manual_correction(
                "Digital Todd has a foundation model.",
                "Digital Todd is a local foundation-model-independent substrate.",
                reason="The statement confused the bridge with the canonical substrate.",
            )
            records = engine.load_corrections()
            self.assertEqual(len(records), 1)
            self.assertEqual(records[0]["original_belief"], record["original_belief"])
            self.assertEqual(records[0]["record_type"], "CORRECTION")
            self.assertEqual(records[0]["source"], "todd")

    def test_supersession_keeps_original_record_visible(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine = SelfCorrectionEngine(f"{tmp}/corrections.jsonl")
            original = engine.record_manual_correction(
                "The system supports one memory store.",
                "The system separates thread, ledger, journal, and graph stores.",
            )
            record = engine.supersede_belief(
                "The system supports one memory store.",
                "The system separates thread, ledger, journal, and graph stores.",
                reason="Store architecture was revised.",
            )
            records = engine.load_corrections()
            self.assertEqual(len(records), 2)
            self.assertEqual(records[0], original)
            self.assertEqual(records[1], record)
            self.assertEqual(records[0]["record_type"], "CORRECTION")
            self.assertEqual(records[1]["record_type"], "BELIEF_SUPERSESSION")

    def test_corrupt_correction_history_blocks_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = f"{tmp}/corrections.jsonl"
            original = b'{"record_type": broken'
            with open(path, "wb") as fh:
                fh.write(original)
            engine = SelfCorrectionEngine(path)
            with self.assertRaisesRegex(RuntimeError, "writes are blocked"):
                engine.record_manual_correction("old", "new")
            with open(path, "rb") as fh:
                self.assertEqual(fh.read(), original)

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


    def test_corrupt_learning_state_blocks_mutation_and_preserves_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = f"{tmp}/learning.json"
            original = b'{"learning_cycles": broken'
            with open(path, "wb") as file:
                file.write(original)

            engine = AdaptiveLearningEngine(path)
            self.assertTrue(engine.write_blocked)
            self.assertTrue(engine.load_errors)

            with self.assertRaisesRegex(RuntimeError, "writes are blocked"):
                engine.record_learning_cycle(
                    cycle_id="blocked",
                    concepts=["cognition"],
                    confidence=0.8,
                    uncertainty=0.2,
                )

            with open(path, "rb") as file:
                self.assertEqual(file.read(), original)
            self.assertEqual(engine.state["learning_cycles"], 0)

    def test_invalid_utf8_learning_state_blocks_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = f"{tmp}/learning.json"
            original = b'{"learning_cycles": "\xff"}'
            with open(path, "wb") as file:
                file.write(original)

            engine = AdaptiveLearningEngine(path)
            self.assertTrue(engine.write_blocked)
            with self.assertRaises(RuntimeError):
                engine.update_concept("cognition", 0.8)

            with open(path, "rb") as file:
                self.assertEqual(file.read(), original)

    def test_invalid_learning_state_shape_blocks_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = f"{tmp}/learning.json"
            with open(path, "w", encoding="utf-8") as file:
                file.write('{"learning_history": []}')

            engine = AdaptiveLearningEngine(path)
            self.assertFalse(engine.write_blocked)

            with open(path, "w", encoding="utf-8") as file:
                file.write('{"learning_history": {}, "concept_updates": "bad"}')

            engine = AdaptiveLearningEngine(path)
            self.assertTrue(engine.write_blocked)
            with self.assertRaises(RuntimeError):
                engine.add_unresolved_question("question", "cycle")
            self.assertEqual(engine.state["question_updates"], 0)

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

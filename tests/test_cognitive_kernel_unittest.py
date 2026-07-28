import unittest

from core.cognitive_os.kernel import CognitiveKernel


class TestCognitiveKernel(unittest.TestCase):

    def test_kernel_initializes(self):

        todd = CognitiveKernel()

        self.assertEqual(
            todd.self_model.identity,
            "Digital Todd"
        )

        self.assertIn(
            "reasoning",
            todd.self_model.capabilities
        )

    def test_kernel_processes_input(self):

        todd = CognitiveKernel()

        result = todd.cycle(
            "What is mathematics?"
        )

        self.assertEqual(
            result.input_text,
            "What is mathematics?"
        )

        self.assertEqual(
            result.interpretation["intent"],
            "question"
        )

    def test_kernel_creates_memory(self):

        todd = CognitiveKernel()

        todd.cycle(
            "Digital Todd is learning."
        )

        self.assertEqual(
            len(todd.episodic_memory),
            1
        )

    def test_kernel_emits_events(self):

        todd = CognitiveKernel()

        todd.cycle(
            "Hello Digital Todd."
        )

        event_types = [
            event.event_type
            for event in todd.events
        ]

        self.assertIn(
            "PERCEPTION",
            event_types
        )

        self.assertIn(
            "REASONING",
            event_types
        )

        self.assertIn(
            "REFLECTION",
            event_types
        )

        self.assertIn(
            "LEARNING",
            event_types
        )


if __name__ == "__main__":
    unittest.main(
        verbosity=2
    )

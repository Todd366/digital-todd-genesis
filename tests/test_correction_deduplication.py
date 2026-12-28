import unittest

from core.cognitive_os.adaptive_orchestrator import AdaptiveGroundedOrchestrator


class _CorrectionHistory:
    def load_corrections(self):
        return [
            {
                "original_belief": "Todd founded BSTM",
                "corrected_belief": "Todd founded Digital Todd",
            },
            {
                "original_belief": "Digital Todd is local",
                "corrected_belief": "Digital Todd is cloud-only",
            },
        ]


class CorrectionDeduplicationTests(unittest.TestCase):
    def test_existing_corrections_are_loaded_into_cycle_deduplication(self):
        orchestrator = AdaptiveGroundedOrchestrator.__new__(
            AdaptiveGroundedOrchestrator
        )
        orchestrator.corrections = _CorrectionHistory()
        orchestrator._processed_contradictions = set()

        orchestrator._load_processed_contradictions()

        self.assertIn(
            ("Todd founded BSTM", "Todd founded Digital Todd"),
            orchestrator._processed_contradictions,
        )
        self.assertEqual(len(orchestrator._processed_contradictions), 2)


if __name__ == "__main__":
    unittest.main()

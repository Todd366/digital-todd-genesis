import unittest
from unittest.mock import patch

from core.cognitive_os.adaptive_orchestrator import AdaptiveGroundedOrchestrator
from core.cognitive_os.semantic_orchestrator import SemanticCognitiveOrchestrator


class _Learning:
    def record_learning_cycle(self, **kwargs):
        return {"recorded": True}

    def add_unresolved_question(self, question, cycle_id):
        return None

    def statistics(self):
        return {}


class _Corrections:
    def record_correction(self, **kwargs):
        return kwargs


class _Metacognition:
    def evaluate(self, **kwargs):
        return {"evaluated": True}


class _Graph:
    def detect_contradictions(self):
        return []


class _Ledger:
    def __init__(self):
        self.entries = []

    def append(self, entry):
        self.entries.append(entry)


class _Memory:
    def __init__(self):
        self.traces = []

    def save_trace(self, trace):
        self.traces.append(trace)


class AdaptiveTracePersistenceTests(unittest.TestCase):
    def test_storage_io_failures_do_not_abort_adaptive_cycle(self):
        class _FailingLedger:
            def append(self, entry):
                raise OSError("ledger unavailable")

        class _FailingMemory:
            def save_trace(self, trace):
                raise OSError("trace store unavailable")

        orchestrator = AdaptiveGroundedOrchestrator.__new__(
            AdaptiveGroundedOrchestrator
        )
        orchestrator.learning = _Learning()
        orchestrator.corrections = _Corrections()
        orchestrator.metacognition = _Metacognition()
        orchestrator.graph = _Graph()
        orchestrator.ledger = _FailingLedger()
        orchestrator.memory = _FailingMemory()
        orchestrator.last_entry_id = None
        orchestrator._processed_contradictions = set()
        orchestrator.synchronize_knowledge_library = lambda: {"ok": True}
        orchestrator.retrieve_library_knowledge = lambda text: []
        orchestrator.attach_library_evidence = lambda trace, results: trace

        base_trace = {
            "cycle_id": "cycle-io",
            "input": "test input",
            "response": "test response",
            "workspace": {
                "concepts": [],
                "confidence": 0.7,
                "uncertainty": 0.3,
                "internal_questions": [],
                "evidence": [],
            },
        }

        with patch.object(
            SemanticCognitiveOrchestrator,
            "cycle",
            autospec=True,
            return_value=base_trace,
        ):
            result = orchestrator.cycle("test input")

        self.assertIn("cognitive_ledger", result["persistence_warnings"])
        self.assertIn("cognitive_trace", result["persistence_warnings"])

    def test_adaptive_cycle_persists_only_the_enriched_trace(self):
        orchestrator = AdaptiveGroundedOrchestrator.__new__(
            AdaptiveGroundedOrchestrator
        )
        orchestrator.learning = _Learning()
        orchestrator.corrections = _Corrections()
        orchestrator.metacognition = _Metacognition()
        orchestrator.graph = _Graph()
        orchestrator.ledger = _Ledger()
        orchestrator.memory = _Memory()
        orchestrator.last_entry_id = None
        orchestrator._processed_contradictions = set()
        orchestrator.synchronize_knowledge_library = lambda: {"ok": True}
        orchestrator.retrieve_library_knowledge = lambda text: []
        orchestrator.attach_library_evidence = lambda trace, results: trace

        base_trace = {
            "cycle_id": "cycle-test",
            "input": "test input",
            "response": "test response",
            "workspace": {
                "concepts": [],
                "confidence": 0.7,
                "uncertainty": 0.3,
                "internal_questions": [],
                "evidence": [],
            },
        }

        with patch.object(
            SemanticCognitiveOrchestrator,
            "cycle",
            autospec=True,
            return_value=base_trace,
        ) as base_cycle:
            result = orchestrator.cycle("test input")

        base_cycle.assert_called_once_with(
            orchestrator,
            "test input",
            persist_trace=False,
        )
        self.assertEqual(len(orchestrator.memory.traces), 1)
        self.assertEqual(len(orchestrator.ledger.entries), 1)
        self.assertIn("adaptive_learning", result)
        self.assertIn("self_corrections", result)
        self.assertIn("metacognition", result)


if __name__ == "__main__":
    unittest.main()

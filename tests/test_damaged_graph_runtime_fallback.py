import unittest

from core.cognitive_os.adaptive_orchestrator import AdaptiveGroundedOrchestrator
from runtime.conversation.engine import ConversationEngine


class _BlockedGraph:
    write_blocked = True
    load_errors = ["invalid JSON"]

    def detect_contradictions(self):
        raise RuntimeError("writes are blocked")


class DamagedGraphRuntimeFallbackTests(unittest.TestCase):
    def test_adaptive_cycle_can_continue_with_read_only_graph(self):
        orchestrator = AdaptiveGroundedOrchestrator.__new__(
            AdaptiveGroundedOrchestrator
        )
        orchestrator.graph = _BlockedGraph()
        orchestrator._processed_contradictions = set()
        trace = {"workspace": {}}

        result = orchestrator.populate_contradictions(trace)

        self.assertEqual(result["workspace"]["contradictions"], [])
        self.assertTrue(result["knowledge_graph_integrity"]["write_blocked"])
        self.assertEqual(
            result["knowledge_graph_integrity"]["load_errors"],
            ["invalid JSON"],
        )

    def test_conversation_startup_skips_seed_for_read_only_graph(self):
        engine = ConversationEngine.__new__(ConversationEngine)
        engine.knowledge_graph = _BlockedGraph()

        engine._seed_knowledge_graph()

        self.assertEqual(
            engine._knowledge_graph_seed_status["status"],
            "blocked",
        )
        self.assertEqual(
            engine._knowledge_graph_seed_status["errors"],
            ["invalid JSON"],
        )


if __name__ == "__main__":
    unittest.main()

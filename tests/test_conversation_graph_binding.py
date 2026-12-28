import unittest
from types import SimpleNamespace

from runtime.conversation.engine import ConversationEngine


class ConversationGraphBindingTests(unittest.TestCase):
    def test_conversation_engine_reuses_orchestrator_graph_instance(self):
        graph = object()
        engine = ConversationEngine.__new__(ConversationEngine)
        engine.orchestrator = SimpleNamespace(graph=graph)

        engine._bind_knowledge_graph()

        self.assertIs(engine.knowledge_graph, graph)
        self.assertIs(engine.knowledge_graph, engine.orchestrator.graph)


if __name__ == "__main__":
    unittest.main()

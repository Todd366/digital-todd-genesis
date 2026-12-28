import unittest
from types import SimpleNamespace

from runtime.conversation.engine import ConversationEngine


class _Ledger:
    def __init__(self, entries):
        self.entries = entries

    def all_entries(self):
        return self.entries


class MemorySearchRelevanceTests(unittest.TestCase):
    def test_search_uses_user_subject_and_evidence_not_internal_response(self):
        relevant = SimpleNamespace(
            subject="BSTM pricing strategy",
            context="Digital Mall launch planning",
            evidence=["P73k proposed funding requirement"],
            content="I recognise this as a goal or creation intention.",
        )
        engine = ConversationEngine.__new__(ConversationEngine)
        engine.ledger = _Ledger([relevant])

        self.assertEqual(engine.search_memory("pricing strategy"), [relevant])
        self.assertEqual(engine.search_memory("creation intention"), [])

    def test_search_includes_persistent_episodic_memory(self):
        class _Memory:
            read_errors = {}

            def search_episodes(self, query):
                self.query = query
                return [{
                    "content": "Digital Mall seller onboarding",
                    "response": "Seller onboarding was part of the launch planning.",
                    "interpretation": {"intent": "planning"},
                    "confidence": 0.8,
                    "retrieval_score": 1.0,
                }]

        memory = _Memory()
        engine = ConversationEngine.__new__(ConversationEngine)
        engine.ledger = _Ledger([])
        engine.orchestrator = SimpleNamespace(memory=memory)

        results = engine.search_memory(
            "what do you remember about Digital Mall"
        )

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].entry_type, "episodic_memory")
        self.assertEqual(
            results[0].subject,
            "Digital Mall seller onboarding",
        )
        self.assertEqual(memory.query, "digital mall")

    def test_generic_recall_prompt_does_not_match_common_words(self):
        entry = SimpleNamespace(
            subject="What we discussed about BSTM",
            context="general conversation",
            evidence=[],
            content="internal response",
        )
        engine = ConversationEngine.__new__(ConversationEngine)
        engine.ledger = _Ledger([entry])

        self.assertEqual(engine.search_memory("what do you remember"), [])

    def test_search_can_match_recorded_context_and_evidence(self):
        entry = SimpleNamespace(
            subject="Digital Mall",
            context="seller onboarding",
            evidence=["payment settlement verification"],
            content="internal response text",
        )
        engine = ConversationEngine.__new__(ConversationEngine)
        engine.ledger = _Ledger([entry])

        self.assertEqual(
            engine.search_memory("payment settlement"),
            [entry],
        )


if __name__ == "__main__":
    unittest.main()

import unittest
from types import SimpleNamespace

from runtime.conversation.engine import ConversationEngine


class _StateStore:
    def __init__(self, previous=None, fail=False):
        self.previous = previous
        self.saved = []
        self.fail = fail

    def latest_for(self, subject):
        return self.previous

    def save(self, state):
        if self.fail:
            raise OSError("state history unavailable")
        self.saved.append(state)
        return state


class CognitiveStateHistoryIntegrationTests(unittest.TestCase):
    def test_subject_extraction_prefers_longest_matching_entity(self):
        class _Ledger:
            def all_entries(self):
                return [
                    SimpleNamespace(subject="Digital Todd", context=None),
                    SimpleNamespace(subject="Digital Todd Genesis", context=None),
                ]

        class _States:
            def all_states(self):
                return []

        engine = ConversationEngine.__new__(ConversationEngine)
        engine.ledger = _Ledger()
        engine.states = _States()

        self.assertEqual(
            engine.extract_subject(
                "what do you know about Digital Todd Genesis?"
            ),
            "Digital Todd Genesis",
        )

    def test_cycle_persists_provisional_state_for_extracted_subject(self):
        previous = SimpleNamespace(
            state_id="previous-state",
            revision_count=2,
        )
        store = _StateStore(previous=previous)
        engine = ConversationEngine.__new__(ConversationEngine)
        engine.states = store
        trace = {
            "cycle_id": "cycle-1",
            "response": "Digital Mall is being developed as a seller platform.",
            "workspace": {
                "entities": [{"name": "Digital Mall", "type": "project"}],
                "concepts": ["seller onboarding"],
                "confidence": 0.75,
                "uncertainty": 0.25,
                "evidence": [
                    {
                        "id": "evidence-1",
                        "content": "Seller onboarding is in scope.",
                    }
                ],
                "contradictions": [],
                "internal_questions": ["What remains unverified?"],
            },
        }

        engine._persist_cognitive_states(
            "What is the Digital Mall status?",
            trace,
        )

        self.assertEqual(len(store.saved), 1)
        state = store.saved[0]
        self.assertEqual(state.subject, "Digital Mall")
        self.assertEqual(state.epistemic_status, "provisional")
        self.assertEqual(state.previous_state_id, "previous-state")
        self.assertEqual(state.revision_count, 3)
        self.assertEqual(state.evidence_ids, ["evidence-1"])
        self.assertEqual(
            state.unresolved_questions,
            ["What remains unverified?"],
        )

    def test_generic_prompt_without_subject_is_not_persisted(self):
        store = _StateStore()
        engine = ConversationEngine.__new__(ConversationEngine)
        engine.states = store

        engine._persist_cognitive_states(
            "what do you remember",
            {
                "cycle_id": "cycle-generic",
                "response": "No subject identified.",
                "workspace": {
                    "entities": [],
                    "concepts": [],
                    "evidence": [],
                    "contradictions": [],
                    "internal_questions": [],
                },
            },
        )

        self.assertEqual(store.saved, [])

    def test_state_history_write_failure_is_recorded_not_raised(self):
        store = _StateStore(fail=True)
        engine = ConversationEngine.__new__(ConversationEngine)
        engine.states = store
        trace = {
            "cycle_id": "cycle-2",
            "response": "provisional",
            "workspace": {
                "entities": [],
                "concepts": ["cognition"],
                "confidence": 0.4,
                "uncertainty": 0.6,
                "evidence": [],
                "contradictions": [],
                "internal_questions": [],
            },
        }

        engine._persist_cognitive_states("Explain cognition", trace)

        self.assertIn(
            "cognitive_state_history",
            trace["persistence_warnings"],
        )


if __name__ == "__main__":
    unittest.main()

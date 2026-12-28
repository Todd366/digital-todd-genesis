import unittest

from core.cognitive_os.adaptive_orchestrator import AdaptiveGroundedOrchestrator
from core.cognitive_os.semantic_orchestrator import SemanticCognitiveOrchestrator


class _BlockedStore:
    write_blocked = True
    load_errors = ["damaged source file"]

    def update(self, **changes):
        raise RuntimeError("writes are blocked")

    def increment_cycles(self):
        raise RuntimeError("writes are blocked")


class _BlockedLearning:
    write_blocked = True
    load_errors = ["damaged learning state"]
    state = {"learning_cycles": 4}

    def record_learning_cycle(self, **kwargs):
        raise RuntimeError("writes are blocked")

    def add_unresolved_question(self, *args):
        raise RuntimeError("writes are blocked")


class PersistenceDegradedModeTests(unittest.TestCase):
    def test_knowledge_library_failure_is_reported_without_raising(self):
        class _FailingLibrary:
            class _Ingestor:
                load_errors = ["damaged source index"]

            class _Index:
                load_errors = ["damaged knowledge index"]
                library_load_errors = ["source library unreadable"]

            ingestor = _Ingestor()
            index = _Index()

            def synchronize(self):
                raise RuntimeError("library writes are blocked")

        orchestrator = AdaptiveGroundedOrchestrator.__new__(
            AdaptiveGroundedOrchestrator
        )
        orchestrator.knowledge_library = _FailingLibrary()

        result = orchestrator.synchronize_knowledge_library()

        self.assertEqual(result["status"], "degraded")
        self.assertEqual(
            result["ingestor_errors"],
            ["damaged source index"],
        )
        self.assertEqual(
            result["index_errors"],
            ["damaged knowledge index"],
        )

    def test_semantic_cycle_helpers_record_blocked_state_stores(self):
        orchestrator = SemanticCognitiveOrchestrator.__new__(
            SemanticCognitiveOrchestrator
        )
        orchestrator.state = _BlockedStore()
        orchestrator.self_model = _BlockedStore()
        orchestrator.persistence_warnings = {}

        self.assertFalse(orchestrator._safe_state_update(state="active"))
        self.assertFalse(orchestrator._safe_self_model_update(state="active"))
        self.assertFalse(orchestrator._safe_self_model_increment())

        self.assertEqual(
            orchestrator.persistence_warnings,
            {
                "cognitive_state": ["damaged source file"],
                "self_model": ["damaged source file"],
            },
        )

    def test_memory_read_failure_does_not_abort_workspace_retrieval(self):
        class _Memory:
            def search_episodes(self, text):
                raise OSError("episodic store unavailable")

        class _Graph:
            def find_about(self, text, limit=10):
                return [{"content": "graph evidence"}]

        orchestrator = SemanticCognitiveOrchestrator.__new__(
            SemanticCognitiveOrchestrator
        )
        orchestrator.memory = _Memory()
        orchestrator.graph = _Graph()
        orchestrator.persistence_warnings = {}

        memories, graph_results = orchestrator.retrieve_relevant_knowledge(
            "Digital Todd",
            [],
            [],
        )

        self.assertEqual(memories, [])
        self.assertEqual(graph_results, [{"content": "graph evidence"}])
        self.assertEqual(
            orchestrator.persistence_warnings["episodic_memory_read"],
            ["episodic store unavailable"],
        )

    def test_entity_extraction_uses_ephemeral_entities_when_registry_is_blocked(self):
        class _BlockedEntities:
            write_blocked = True
            load_errors = ["damaged entity registry"]

            def all(self):
                return []

            def create_or_update(self, *args, **kwargs):
                raise RuntimeError("writes are blocked")

            def normalize(self, name):
                return name.lower().strip()

        orchestrator = SemanticCognitiveOrchestrator.__new__(
            SemanticCognitiveOrchestrator
        )
        orchestrator.entities = _BlockedEntities()
        orchestrator.persistence_warnings = {}

        entities = orchestrator.identify_entities(
            "Digital Todd Genesis describes Digital Todd as a cognitive system with learning",
            [],
        )
        relationships = orchestrator.infer_relationships(
            "Digital Todd Genesis describes Digital Todd as a cognitive system with learning",
            entities,
        )

        self.assertEqual(
            {entity["name"] for entity in entities},
            {"Digital Todd", "Digital Todd Genesis"},
        )
        self.assertTrue(relationships)
        self.assertEqual(
            orchestrator.persistence_warnings["entity_registry"],
            ["damaged entity registry"],
        )

    def test_semantic_learning_skips_blocked_graph_but_keeps_episode(self):
        class _Graph:
            write_blocked = True
            load_errors = ["damaged graph"]

            def add_relationship(self, *args, **kwargs):
                raise RuntimeError("writes are blocked")

        class _Memory:
            def __init__(self):
                self.episodes = []

            def save_episode(self, **kwargs):
                self.episodes.append(kwargs)

        orchestrator = SemanticCognitiveOrchestrator.__new__(
            SemanticCognitiveOrchestrator
        )
        orchestrator.graph = _Graph()
        orchestrator.memory = _Memory()
        orchestrator.persistence_warnings = {}
        orchestrator.infer_relationships = lambda text, entities: [
            ("Todd", "building", "Digital Todd")
        ]
        workspace = type(
            "Workspace",
            (),
            {
                "entities": [],
                "confidence": 0.7,
                "uncertainty": 0.3,
            },
        )()

        orchestrator.learn(
            "Todd is building Digital Todd",
            "creation",
            workspace,
            "internal response",
        )

        self.assertEqual(len(orchestrator.memory.episodes), 1)
        self.assertEqual(
            orchestrator.persistence_warnings["knowledge_graph"],
            ["damaged graph"],
        )

    def test_adaptive_learning_block_does_not_abort_cognitive_cycle(self):
        orchestrator = AdaptiveGroundedOrchestrator.__new__(
            AdaptiveGroundedOrchestrator
        )
        orchestrator.learning = _BlockedLearning()
        trace = {
            "cycle_id": "cycle-1",
            "workspace": {
                "concepts": [],
                "confidence": 0.5,
                "uncertainty": 0.5,
                "internal_questions": ["what remains unknown"],
            },
        }

        result = orchestrator.learn_adaptively(trace)

        self.assertTrue(result["write_blocked"])
        self.assertEqual(result["learning_cycles"], 4)
        self.assertEqual(result["load_errors"], ["damaged learning state"])


if __name__ == "__main__":
    unittest.main()

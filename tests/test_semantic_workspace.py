import tempfile
import unittest

from core.knowledge.entities.entity_registry import (
    EntityRegistry
)

from core.knowledge.graph.knowledge_graph import (
    KnowledgeGraph
)

from core.cognitive_os.workspace.cognitive_workspace import (
    CognitiveWorkspace
)


class TestSemanticWorkspace(unittest.TestCase):

    def test_entity_persistence(self):

        with tempfile.TemporaryDirectory() as tmp:

            registry = EntityRegistry(
                f"{tmp}/entities.json"
            )

            entity = (
                registry.create_or_update(
                    "Digital Todd",
                    "SYSTEM",
                    "A cognitive system"
                )
            )

            registry2 = EntityRegistry(
                f"{tmp}/entities.json"
            )

            loaded = registry2.get(
                "Digital Todd"
            )

            self.assertIsNotNone(
                loaded
            )

            self.assertEqual(
                loaded["type"],
                "SYSTEM"
            )


    def test_graph_relationship(self):

        with tempfile.TemporaryDirectory() as tmp:

            graph = KnowledgeGraph(
                f"{tmp}/graph.json"
            )

            graph.add_relationship(
                "Todd",
                "building",
                "Digital Todd Genesis",
                confidence=0.95
            )

            results = (
                graph.find_about(
                    "Todd"
                )
            )

            self.assertEqual(
                len(results),
                1
            )

            self.assertEqual(
                results[0]["relation"],
                "building"
            )


    def test_workspace_evidence(self):

        workspace = CognitiveWorkspace(
            cycle_id="test",
            input_text=(
                "What do you know?"
            )
        )

        workspace.add_evidence(
            "memory",
            "Todd is building Digital Todd.",
            0.9
        )

        workspace.add_question(
            "What else do I know?"
        )

        workspace.add_hypothesis(
            "Todd is the creator."
        )

        snapshot = (
            workspace.snapshot()
        )

        self.assertEqual(
            len(
                snapshot[
                    "evidence"
                ]
            ),
            1
        )

        self.assertEqual(
            len(
                snapshot[
                    "internal_questions"
                ]
            ),
            1
        )

        self.assertEqual(
            len(
                snapshot[
                    "hypotheses"
                ]
            ),
            1
        )


    def test_fact_deduplication(self):

        with tempfile.TemporaryDirectory() as tmp:

            graph = KnowledgeGraph(
                f"{tmp}/graph.json"
            )

            first = graph.add_fact(
                "Digital Todd",
                "status",
                "active",
                confidence=0.8,
                source="test"
            )

            second = graph.add_fact(
                "digital todd",
                "STATUS",
                "ACTIVE",
                confidence=0.9,
                source="different_test"
            )

            self.assertEqual(
                first,
                second
            )

            self.assertEqual(
                len(
                    graph.data["facts"]
                ),
                1
            )


    def test_conflicting_facts_are_preserved(self):

        with tempfile.TemporaryDirectory() as tmp:

            graph = KnowledgeGraph(
                f"{tmp}/graph.json"
            )

            graph.add_fact(
                "Digital Todd",
                "status",
                "active",
                confidence=0.8
            )

            graph.add_fact(
                "Digital Todd",
                "status",
                "paused",
                confidence=0.6
            )

            self.assertEqual(
                len(
                    graph.data["facts"]
                ),
                2
            )

            contradictions = (
                graph.detect_contradictions()
            )

            self.assertEqual(
                len(contradictions),
                1
            )


    def test_research_loop_uses_canonical_graph(self):

        from runtime.research.research_loop import (
            ResearchLoop
        )

        loop = ResearchLoop()

        self.assertEqual(
            type(loop.graph).__module__,
            "core.knowledge.graph.knowledge_graph"
        )

        self.assertEqual(
            type(loop.graph).__name__,
            "KnowledgeGraph"
        )


    def test_fact_persistence_after_reload(self):

        with tempfile.TemporaryDirectory() as tmp:

            path = f"{tmp}/graph.json"

            graph = KnowledgeGraph(
                path
            )

            graph.add_fact(
                "Todd",
                "building",
                "Digital Todd Genesis",
                confidence=0.95,
                source="test"
            )

            reloaded = KnowledgeGraph(
                path
            )

            results = reloaded.find_about(
                "Todd"
            )

            self.assertEqual(
                len(results),
                1
            )

            self.assertEqual(
                results[0]["subject"],
                "Todd"
            )

            self.assertEqual(
                results[0]["value"],
                "Digital Todd Genesis"
            )


if __name__ == "__main__":

    unittest.main(
        verbosity=2
    )

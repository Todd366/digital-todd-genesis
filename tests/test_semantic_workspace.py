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


if __name__ == "__main__":

    unittest.main(
        verbosity=2
    )

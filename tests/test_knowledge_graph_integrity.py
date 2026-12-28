import json
import tempfile
import unittest
from pathlib import Path

from core.knowledge.graph.knowledge_graph import KnowledgeGraph


class KnowledgeGraphIntegrityTests(unittest.TestCase):
    def test_corrupt_graph_is_read_only_and_original_bytes_are_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "knowledge_graph.json"
            original = b'{"relationships": [broken json'
            path.write_bytes(original)

            graph = KnowledgeGraph(str(path))

            self.assertTrue(graph.write_blocked)
            self.assertTrue(graph.load_errors)
            with self.assertRaisesRegex(RuntimeError, "writes are blocked"):
                graph.add_fact("Digital Todd", "status", "active")
            self.assertEqual(path.read_bytes(), original)

    def test_invalid_utf8_graph_blocks_writes_without_overwriting(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "knowledge_graph.json"
            original = b'{"facts": "\xff"}'
            path.write_bytes(original)

            graph = KnowledgeGraph(str(path))
            self.assertTrue(graph.write_blocked)
            with self.assertRaises(RuntimeError):
                graph.add_fact("Todd", "status", "active")
            self.assertEqual(path.read_bytes(), original)

    def test_invalid_graph_shape_blocks_writes_without_overwriting(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "knowledge_graph.json"
            original = json.dumps({
                "relationships": [{"subject": "A", "relation": "knows"}],
                "facts": [],
                "contradictions": [],
            }).encode("utf-8")
            path.write_bytes(original)

            graph = KnowledgeGraph(str(path))

            self.assertTrue(graph.write_blocked)
            with self.assertRaises(RuntimeError):
                graph.detect_contradictions()
            self.assertEqual(path.read_bytes(), original)

    def test_valid_graph_remains_writable_and_preserves_extra_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "knowledge_graph.json"
            path.write_text(
                json.dumps({
                    "relationships": [],
                    "facts": [],
                    "contradictions": [],
                    "custom_metadata": {"owner": "Digital Todd"},
                }),
                encoding="utf-8",
            )

            graph = KnowledgeGraph(str(path))
            graph.add_fact("Digital Todd", "status", "active")

            saved = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(saved["custom_metadata"]["owner"], "Digital Todd")
            self.assertEqual(len(saved["facts"]), 1)
            self.assertFalse(graph.write_blocked)


if __name__ == "__main__":
    unittest.main()
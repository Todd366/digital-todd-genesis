import json
import tempfile
import unittest
from pathlib import Path

from core.cognitive_state.manager import CognitiveStateManager
from core.knowledge.knowledge_engine import KnowledgeEngine


class StatefulJsonStoreSafetyTests(unittest.TestCase):
    def test_corrupt_cognitive_state_blocks_update_and_preserves_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.json"
            original = b'{"state": broken'
            path.write_bytes(original)

            manager = CognitiveStateManager(str(path))
            self.assertTrue(manager.write_blocked)
            self.assertTrue(manager.load_errors)
            with self.assertRaisesRegex(RuntimeError, "writes are blocked"):
                manager.update(state="active")
            self.assertEqual(path.read_bytes(), original)

    def test_invalid_utf8_cognitive_state_blocks_update(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.json"
            original = b'{"state": "\xff"}'
            path.write_bytes(original)

            manager = CognitiveStateManager(str(path))
            self.assertTrue(manager.write_blocked)
            with self.assertRaises(RuntimeError):
                manager.update(state="active")
            self.assertEqual(path.read_bytes(), original)

    def test_non_object_cognitive_state_blocks_update(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.json"
            original = b'[]'
            path.write_bytes(original)

            manager = CognitiveStateManager(str(path))
            with self.assertRaises(RuntimeError):
                manager.update(state="active")
            self.assertEqual(path.read_bytes(), original)

    def test_corrupt_knowledge_store_blocks_assimilation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "knowledge.json"
            original = b'[{"observation": "kept"}, broken]'
            path.write_bytes(original)

            engine = KnowledgeEngine(str(path))
            with self.assertRaisesRegex(RuntimeError, "writes are blocked"):
                engine.assimilate("new observation")
            self.assertEqual(path.read_bytes(), original)

    def test_invalid_utf8_knowledge_store_blocks_assimilation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "knowledge.json"
            original = b'{"observation": "\xff"}'
            path.write_bytes(original)

            engine = KnowledgeEngine(str(path))
            self.assertTrue(engine.write_blocked)
            with self.assertRaises(RuntimeError):
                engine.assimilate("new observation")
            self.assertEqual(path.read_bytes(), original)

    def test_valid_knowledge_store_still_assimilates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "knowledge.json"
            path.write_text("[]", encoding="utf-8")

            engine = KnowledgeEngine(str(path))
            entry = engine.assimilate("new observation")

            saved = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(saved, [entry])


if __name__ == "__main__":
    unittest.main()

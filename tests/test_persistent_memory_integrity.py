import json
import tempfile
import unittest
from pathlib import Path

from core.memory.persistent_memory import PersistentMemory


class PersistentMemoryIntegrityTests(unittest.TestCase):
    def test_corrupt_semantic_store_blocks_writes_and_preserves_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            semantic = base / "semantic_memory.json"
            original = b'{"concepts": broken'
            semantic.write_bytes(original)

            memory = PersistentMemory(str(base))
            self.assertTrue(memory.semantic_write_blocked)
            self.assertTrue(memory.semantic_load_errors)

            with self.assertRaisesRegex(RuntimeError, "writes are blocked"):
                memory.add_concept("new concept")

            self.assertEqual(semantic.read_bytes(), original)

    def test_invalid_semantic_shape_blocks_writes(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            semantic = base / "semantic_memory.json"
            original = json.dumps({
                "concepts": [],
                "relationships": []
            }).encode("utf-8")
            semantic.write_bytes(original)

            memory = PersistentMemory(str(base))
            with self.assertRaises(RuntimeError):
                memory.add_concept("new concept")
            self.assertEqual(semantic.read_bytes(), original)

    def test_valid_semantic_store_preserves_extra_metadata(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            semantic = base / "semantic_memory.json"
            semantic.write_text(json.dumps({
                "concepts": {},
                "relationships": [],
                "metadata": {"owner": "Digital Todd"}
            }), encoding="utf-8")

            memory = PersistentMemory(str(base))
            memory.add_concept("evidence")

            saved = json.loads(semantic.read_text(encoding="utf-8"))
            self.assertEqual(saved["metadata"], {"owner": "Digital Todd"})
            self.assertIn("evidence", saved["concepts"])

    def test_jsonl_recovers_valid_records_around_invalid_utf8(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            episodes = base / "episodic_memory.jsonl"
            episodes.write_bytes(
                b'{"content": "first"}\n'
                + b"\xff\n"
                + b'{"content": "second"}\n'
            )

            memory = PersistentMemory(str(base))
            loaded = memory.load_episodes()

            self.assertEqual(
                [item["content"] for item in loaded],
                ["first", "second"],
            )
            self.assertEqual(memory.read_errors[str(episodes)][0]["line"], 2)
            self.assertIn(
                "invalid UTF-8",
                memory.read_errors[str(episodes)][0]["error"],
            )

    def test_episode_search_uses_normalized_context_and_response_tokens(self):
        with tempfile.TemporaryDirectory() as tmp:
            memory = PersistentMemory(tmp)
            memory.save_episode(
                content="Digital Mall planning",
                interpretation={"intent": "launch"},
                response="Seller onboarding and payment settlement were discussed.",
                confidence=0.8,
                uncertainty=0.2,
            )

            results = memory.search_episodes("seller onboarding")

            self.assertEqual(len(results), 1)
            self.assertEqual(results[0]["content"], "Digital Mall planning")
            self.assertGreater(results[0]["retrieval_score"], 0)

    def test_jsonl_read_errors_are_exposed_without_dropping_valid_records(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            episodes = base / "episodic_memory.jsonl"
            episodes.write_text(
                '{"content": "valid episode"}\nnot-json\n',
                encoding="utf-8"
            )

            memory = PersistentMemory(str(base))
            loaded = memory.load_episodes()

            self.assertEqual(len(loaded), 1)
            self.assertEqual(loaded[0]["content"], "valid episode")
            self.assertEqual(
                memory.read_errors[str(episodes)][0]["line"],
                2
            )
            self.assertIn("not-json", episodes.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()

import json
import tempfile
import unittest
from pathlib import Path

from core.knowledge.entities.entity_registry import EntityRegistry


class EntityRegistryIntegrityTests(unittest.TestCase):
    def test_corrupt_registry_blocks_updates_and_preserves_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "entities.json"
            original = b'{"todd": broken'
            path.write_bytes(original)

            registry = EntityRegistry(str(path))
            self.assertTrue(registry.write_blocked)
            with self.assertRaisesRegex(RuntimeError, "writes are blocked"):
                registry.create_or_update("Todd", description="creator")

            self.assertEqual(path.read_bytes(), original)
            self.assertEqual(registry.entities, {})

    def test_invalid_registry_shape_blocks_updates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "entities.json"
            original = b'[]'
            path.write_bytes(original)

            registry = EntityRegistry(str(path))
            self.assertTrue(registry.write_blocked)
            with self.assertRaises(RuntimeError):
                registry.create_or_update("Todd")

            self.assertEqual(path.read_bytes(), original)

    def test_valid_registry_remains_writable(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "entities.json"
            registry = EntityRegistry(str(path))

            entity = registry.create_or_update(
                "Todd",
                entity_type="PERSON",
                description="Creator",
            )

            saved = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(saved["todd"]["id"], entity["id"])
            self.assertFalse(registry.write_blocked)


if __name__ == "__main__":
    unittest.main()

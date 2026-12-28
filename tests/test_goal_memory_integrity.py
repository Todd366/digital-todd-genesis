import json
import tempfile
import unittest
from pathlib import Path

from core.goals.goal_memory import GoalMemory


class GoalMemoryIntegrityTests(unittest.TestCase):
    def test_corrupt_goal_store_blocks_mutation_and_preserves_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "goals.json"
            original = b'[{"description": broken}]'
            path.write_bytes(original)

            goals = GoalMemory(str(path))
            self.assertTrue(goals.write_blocked)
            self.assertTrue(goals.load_errors)

            with self.assertRaisesRegex(RuntimeError, "writes are blocked"):
                goals.add_goal("Protect persistent data")

            self.assertEqual(path.read_bytes(), original)
            self.assertEqual(goals.goals, [])

    def test_invalid_utf8_goal_store_blocks_mutation(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "goals.json"
            original = b'{"description": "\xff"}'
            path.write_bytes(original)

            goals = GoalMemory(str(path))
            self.assertTrue(goals.write_blocked)
            with self.assertRaises(RuntimeError):
                goals.add_goal("new goal")
            self.assertEqual(path.read_bytes(), original)

    def test_invalid_goal_shape_blocks_status_updates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "goals.json"
            original = b'{"goals": []}'
            path.write_bytes(original)

            goals = GoalMemory(str(path))
            self.assertTrue(goals.write_blocked)

            with self.assertRaises(RuntimeError):
                goals.update_status("goal-1", "COMPLETED")

            self.assertEqual(path.read_bytes(), original)

    def test_valid_goal_store_remains_writable(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "goals.json"
            path.write_text("[]", encoding="utf-8")

            goals = GoalMemory(str(path))
            created = goals.add_goal("Protect persistent data")

            saved = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(saved, [created])
            self.assertFalse(goals.write_blocked)


if __name__ == "__main__":
    unittest.main()

import json
import tempfile
import unittest

from pathlib import Path

from core.memory.persistent_memory import (
    PersistentMemory
)


class TestPersistentMemory(unittest.TestCase):

    def test_episode_persists(self):

        with tempfile.TemporaryDirectory() as tmp:

            memory = PersistentMemory(
                tmp
            )

            memory.save_episode(
                content=(
                    "Digital Todd is learning."
                ),
                interpretation={
                    "intent":
                        "statement"
                },
                response=(
                    "Memory recorded."
                ),
                confidence=0.8,
                uncertainty=0.2
            )

            memory2 = PersistentMemory(
                tmp
            )

            episodes = (
                memory2.load_episodes()
            )

            self.assertEqual(
                len(episodes),
                1
            )

            self.assertEqual(
                episodes[0][
                    "content"
                ],
                "Digital Todd is learning."
            )


    def test_concept_persists(self):

        with tempfile.TemporaryDirectory() as tmp:

            memory = PersistentMemory(
                tmp
            )

            memory.add_concept(
                "mathematics",
                "domain"
            )

            memory2 = PersistentMemory(
                tmp
            )

            self.assertIn(
                "mathematics",
                memory2.semantic[
                    "concepts"
                ]
            )


if __name__ == "__main__":

    unittest.main(
        verbosity=2
    )

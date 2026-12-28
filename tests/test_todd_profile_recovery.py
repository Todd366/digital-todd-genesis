import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import core.identity.todd_profile as profile_module
from core.identity.todd_profile import ToddProfile


class ToddProfileRecoveryTests(unittest.TestCase):
    def test_recent_ideas_recovers_valid_records_around_invalid_utf8(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ideas.jsonl"
            first = {"content": "first idea"}
            second = {"content": "second idea"}
            path.write_bytes(
                json.dumps(first).encode("utf-8")
                + b"\n\xff\n"
                + json.dumps(second).encode("utf-8")
                + b"\n"
            )

            with patch.object(profile_module, "IDEAS_PATH", path):
                profile = ToddProfile()
                ideas = profile.recent_ideas(limit=10)

            self.assertEqual(ideas, [first, second])
            self.assertEqual(profile.read_errors[str(path)][0]["line"], 2)

    def test_invalid_non_object_profile_record_is_reported(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "skills.jsonl"
            path.write_text('[]\n{"name": "skill"}\n', encoding="utf-8")

            with patch.object(profile_module, "SKILLS_PATH", path):
                profile = ToddProfile()
                skills = profile.self_created_skills()

            self.assertEqual(skills, [{"name": "skill"}])
            self.assertEqual(profile.read_errors[str(path)][0]["line"], 1)


if __name__ == "__main__":
    unittest.main()

import json
import tempfile
import unittest
from pathlib import Path

from core.conversation.preferences import ConversationPrefs


class ConversationPreferencesIntegrityTests(unittest.TestCase):
    def test_corrupt_preferences_block_persistent_updates(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "prefs.json"
            original = b'{"show_sources": broken'
            path.write_bytes(original)

            prefs = ConversationPrefs(str(path), persist=True)
            self.assertTrue(prefs.write_blocked)

            with self.assertRaisesRegex(RuntimeError, "writes are blocked"):
                prefs.set("show_sources", False)

            self.assertEqual(path.read_bytes(), original)
            self.assertTrue(prefs.get("show_sources"))

    def test_valid_preferences_remain_writable(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "prefs.json"
            prefs = ConversationPrefs(str(path), persist=True)

            prefs.set("show_sources", False)

            self.assertFalse(json.loads(path.read_text())["show_sources"])
            self.assertFalse(prefs.write_blocked)

    def test_session_only_preferences_do_not_write(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "prefs.json"
            prefs = ConversationPrefs(str(path), persist=False)

            prefs.set("show_sources", False)

            self.assertFalse(prefs.get("show_sources"))
            self.assertFalse(path.exists())


if __name__ == "__main__":
    unittest.main()

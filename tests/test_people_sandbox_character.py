import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from core.identity.people_profiles import PeopleProfileStore
from core.sandbox.private_sandbox import PrivateSandbox
from core.identity.character_profile import style_for, opening
from core.identity.guest_policy import policy_for, allowed
from core.conversation.thread_memory import ThreadMemory
from core.conversation.recall_skills import answer_recall
from runtime.conversation.engine import ConversationEngine


class PeopleProfileTests(unittest.TestCase):
    def test_profile_record_and_delete_are_explicit_and_todd_only_policy(self):
        with tempfile.TemporaryDirectory() as tmp:
            store = PeopleProfileStore(Path(tmp) / "profiles.jsonl")
            record = store.record("Mpho", "Prefers Setswana in decisions.")
            records, error = store.get("Mpho")
            self.assertIsNone(error)
            self.assertEqual(records[0]["fact"], "Prefers Setswana in decisions.")
            self.assertEqual(store.delete_person("Mpho"), 1)
            self.assertEqual(store.get("Mpho")[0], [])
        self.assertTrue(policy_for(True)["people_profiles"])
        self.assertFalse(policy_for(False)["people_profiles"])
        self.assertFalse(allowed("people_profiles", False))


class PrivateSandboxTests(unittest.TestCase):
    def test_sandbox_enforces_capacity_plain_names_and_labels_content(self):
        with tempfile.TemporaryDirectory() as tmp:
            sandbox = PrivateSandbox(tmp, capacity_bytes=100)
            record = sandbox.write_thought("idea", "A sandbox thought")
            self.assertEqual(record["label"], "own_thought_unverified")
            self.assertEqual(sandbox.read_thought("idea"), "A sandbox thought")
            self.assertIn("idea.txt", sandbox.list_thoughts())
            with self.assertRaises(ValueError):
                sandbox.write_thought("../outside", "no")
            sandbox.capacity_bytes = 10
            with self.assertRaisesRegex(RuntimeError, "capacity exceeded"):
                sandbox.write_thought("too-big", "x" * 100)

    def test_sandbox_is_todd_enabled_but_not_guest_enabled(self):
        self.assertTrue(policy_for(True)["sandbox_actions"])
        self.assertFalse(policy_for(False)["sandbox_actions"])


class CharacterProfileTests(unittest.TestCase):
    def test_context_selects_serious_style_and_no_inner_feeling_claim(self):
        self.assertEqual(style_for("gold trade risk"), "serious")
        self.assertEqual(style_for("tell me a joke"), "dry-wry")
        self.assertEqual(opening("gold trade risk"), "Directly:")


class CrossThreadRecallTests(unittest.TestCase):
    def test_todd_can_search_another_thread_and_guest_cannot(self):
        with tempfile.TemporaryDirectory() as tmp:
            old = ThreadMemory(session_id="cablink-plan", directory=tmp)
            old.add("What changed in CabLink", "The route queue is blocked.")
            cur = ThreadMemory(session_id="general", directory=tmp)
            cur.add("hello", "hi")
            out = answer_recall(
                "what did you say about CabLink", cur, allow_previous=True
            )
            self.assertIn("other recorded threads", out)
            self.assertIn("route queue is blocked", out)
            guest = answer_recall(
                "what did you say about CabLink", cur, allow_previous=False
            )
            self.assertIn("only share earlier sessions with Todd", guest)


class EnginePeopleSandboxTests(unittest.TestCase):
    def test_engine_records_profile_and_sandbox_thought_locally(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine = ConversationEngine.__new__(ConversationEngine)
            engine._policy_allowed = lambda action: True
            root = Path(tmp)
            with patch("core.identity.people_profiles.dt_path",
                       side_effect=lambda rel: str(root / rel)), patch(
                "core.sandbox.private_sandbox.dt_path",
                side_effect=lambda rel: str(root / rel)
            ):
                profile_reply = engine._people_sandbox_reply(
                    "profile: Mpho | Prefers Setswana"
                )
                self.assertIn("Recorded", profile_reply)
                profile = engine._people_sandbox_reply("show profile Mpho")
                self.assertIn("Prefers Setswana", profile)
                delete = engine._people_sandbox_reply("delete profile Mpho")
                self.assertIn("Deleted", delete)

                thought = engine._people_sandbox_reply(
                    "sandbox thought: idea | Keep this unverified"
                )
                self.assertIn("no code was executed", thought)
                listed = engine._people_sandbox_reply("sandbox list")
                self.assertIn("idea.txt", listed)
                read = engine._people_sandbox_reply("sandbox read idea")
                self.assertIn("Keep this unverified", read)


if __name__ == "__main__":
    unittest.main()

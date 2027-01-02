import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from core.caretaker.state import CaretakerState
from core.caretaker.cycle import CaretakerCycle
from core.identity.capabilities import answer as capability_answer
from runtime.conversation.engine import ConversationEngine


class CaretakerStateTests(unittest.TestCase):
    def test_persistent_work_is_resumable_and_declines_are_recorded(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.json"
            events = Path(tmp) / "events.jsonl"
            state = CaretakerState(path, events)
            state.recover_after_restart("first-runtime")
            queued = state.add_work("Review the local roadmap")
            active = state.start_next_work()
            self.assertEqual(active["id"], queued["id"])
            recovered = CaretakerState(path, events)
            interrupted = recovered.recover_after_restart("new-runtime")
            self.assertEqual(interrupted, [queued["id"]])
            self.assertEqual(recovered.active_work()[0]["status"], "interrupted")
            resumed = recovered.resume_interrupted(queued["id"])
            self.assertEqual(resumed["status"], "active")
            declined = recovered.transition_work(
                queued["id"], "declined", reason="Out of scope"
            )
            self.assertEqual(declined["status"], "declined")
            records = [json.loads(line) for line in events.read_text().splitlines()]
            self.assertTrue(any(r["event_type"] == "work_recovered_after_restart" for r in records))
            self.assertTrue(any(
                r["event_type"] == "work_transition"
                and r["details"]["status"] == "declined"
                for r in records
            ))

    def test_preferences_expire_and_focus_is_persisted(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = CaretakerState(Path(tmp) / "state.json", Path(tmp) / "events.jsonl")
            state.set_focus("Activation", until="2030-01-08")
            state.mute_topic("Mall", until="2030-01-08")
            reloaded = CaretakerState(state.path, state.events_path)
            self.assertEqual(reloaded.state["focus"]["topic"], "Activation")
            self.assertTrue(reloaded.is_quiet("Mall update"))
            self.assertFalse(reloaded.is_quiet("CabLink update"))
            self.assertEqual(reloaded.quiet_topics(
                now=datetime(2031, 1, 1, tzinfo=timezone.utc)
            ), [])

    def test_corrupt_state_blocks_writes_without_replacing_original(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "state.json"
            original = b"{broken"
            path.write_bytes(original)
            state = CaretakerState(path, Path(tmp) / "events.jsonl")
            with self.assertRaisesRegex(RuntimeError, "writes are blocked"):
                state.add_work("Anything")
            self.assertEqual(path.read_bytes(), original)

    def test_conversation_commands_save_preferences_and_control_work(self):
        with tempfile.TemporaryDirectory() as tmp:
            engine = ConversationEngine.__new__(ConversationEngine)
            engine._policy_allowed = lambda action: True
            with patch("core.caretaker.state.dt_path", side_effect=lambda p: str(Path(tmp) / p)):
                reply = engine._caretaker_reply(
                    "I'm working on Activation this week, don't bug me about Mall."
                )
                self.assertIn("Saved focus on Activation", reply)
                self.assertEqual(
                    engine._caretaker_reply("my focus"),
                    "Focus: Activation; Quiet topics: Mall",
                )
                added = engine._caretaker_reply("add work: Review the roadmap")
                work_id = added.rsplit("[", 1)[1].rstrip("]")
                started = engine._caretaker_reply("pick up work")
                self.assertIn(work_id, started)
                declined = engine._caretaker_reply(
                    f"decline work {work_id} because it is out of scope"
                )
                self.assertIn("Declined Review the roadmap", declined)

    def test_guest_cannot_read_or_change_caretaker_state(self):
        engine = ConversationEngine.__new__(ConversationEngine)
        engine._policy_allowed = lambda action: False
        self.assertIn("Only Todd", engine._caretaker_reply("focus: Activation"))
        self.assertIn("available only to Todd", engine._caretaker_reply("my work"))

    def test_capability_report_states_continuity_is_partial(self):
        answer = capability_answer("can you save my focus preferences?")
        self.assertIn("Partly.", answer)
        self.assertIn("no background wake cycle", answer)

    def test_corrupt_persistent_state_is_reported_as_unavailable(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "data" / "caretaker" / "state.json"
            path.parent.mkdir(parents=True)
            original = b"{broken"
            path.write_bytes(original)
            engine = ConversationEngine.__new__(ConversationEngine)
            engine._policy_allowed = lambda action: True
            engine.remember_conversation = lambda message: None
            with patch("core.caretaker.state.dt_path",
                       side_effect=lambda relative: str(root / relative)):
                reply = engine._answer_impl("my work")
            self.assertIn("state is unavailable", reply)
            self.assertIn("not assumed", reply)
            self.assertEqual(path.read_bytes(), original)

    def test_local_cycle_checkpoints_and_recovers_without_external_actions(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            state_path = root / "state.json"
            events_path = root / "events.jsonl"
            cycles_path = root / "cycles.jsonl"
            state = CaretakerState(state_path, events_path)
            state.add_work("Review local health")
            state.start_next_work()
            cycle = CaretakerCycle(
                state_path, events_path, cycles_path,
                audit=lambda: {"status": "operational", "integrity_errors": 0},
            )
            first = cycle.run_once()
            second = cycle.run_once()
            self.assertEqual(first["status"], "operational")
            self.assertEqual(first["work_counts"], {"active": 1})
            self.assertEqual(second["work_counts"], {"active": 1})
            self.assertFalse(second["status_changed"])
            records = [json.loads(line) for line in cycles_path.read_text().splitlines()]
            self.assertEqual(len(records), 2)
            self.assertEqual(
                CaretakerState(state_path, events_path).active_work()[0]["status"],
                "active",
            )

    def test_cycle_reports_unreadable_state_without_treating_it_as_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            state_path = root / "state.json"
            original = b"{broken"
            state_path.write_bytes(original)
            cycle = CaretakerCycle(
                state_path,
                root / "events.jsonl",
                root / "cycles.jsonl",
                audit=lambda: {"status": "operational", "integrity_errors": 0},
            )
            row = cycle.run_once()
            self.assertEqual(row["status"], "degraded")
            self.assertIsNone(row["work_counts"])
            self.assertEqual(
                row["state_error"], "persistent caretaker state unavailable"
            )
            self.assertEqual(state_path.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()

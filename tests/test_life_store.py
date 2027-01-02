import json
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from core.life.store import LifeStore, _canonical_hash
from core.identity.capabilities import answer as capability_answer
from runtime.conversation.engine import ConversationEngine


class Clock:
    def __init__(self):
        self.value = datetime(2027, 1, 2, 15, 45, tzinfo=timezone.utc)

    def __call__(self):
        return self.value.isoformat()

    def advance(self, **kwargs):
        self.value += timedelta(**kwargs)


class LifeStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.clock = Clock()
        self.store = self.make_store()

    def tearDown(self):
        self.temp.cleanup()

    def make_store(self):
        return LifeStore(
            root=self.root / "life",
            events_path=self.root / "events" / "event_log.jsonl",
            checkpoint_path=self.root / "events" / "checkpoint.json",
            now_fn=self.clock,
            checkpoint_every=2,
        )

    def test_state_snapshot_matches_event_hash_and_recovers_interruption(self):
        task = self.store.add_task("Review local integrity")
        event = json.loads(self.store.events_path.read_text().splitlines()[-1])
        snapshot = json.loads(self.store.state_path.read_text())
        self.assertEqual(event["after_hash"], _canonical_hash(snapshot))
        self.assertEqual(snapshot, event["state_after"])

        snapshot["work_queue"] = []
        self.store.state_path.write_text(json.dumps(snapshot))
        recovered = self.make_store()
        self.assertEqual(recovered.recovery_status, "recovered")
        self.assertEqual(recovered.state["work_queue"][0]["task_id"], task["task_id"])
        self.assertEqual(
            json.loads(recovered.state_path.read_text()),
            json.loads(recovered.events_path.read_text().splitlines()[-1])["state_after"],
        )

    def test_tampered_event_chain_blocks_mutation_without_overwriting_history(self):
        self.store.add_task("Keep the log intact")
        original_state = self.store.state_path.read_bytes()
        lines = self.store.events_path.read_text().splitlines()
        record = json.loads(lines[0])
        record["note"] = "tampered"
        lines[0] = json.dumps(record)
        self.store.events_path.write_text("\n".join(lines) + "\n")

        recovered = self.make_store()
        self.assertEqual(recovered.recovery_status, "degraded")
        with self.assertRaisesRegex(RuntimeError, "writes are blocked"):
            recovered.add_task("This must not be written")
        self.assertEqual(recovered.state_path.read_bytes(), original_state)

    def test_checkpoint_cadence_and_clean_exit_state_hash(self):
        first = self.store.process_cycle()
        self.assertFalse(first["checkpoint_written"])
        self.assertFalse(self.store.checkpoint_path.exists())
        second = self.store.process_cycle()
        self.assertTrue(second["checkpoint_written"])
        checkpoint = json.loads(self.store.checkpoint_path.read_text())
        event = next(
            row for row in self.store._events()
            if row["event_id"] == checkpoint["last_event_id"]
        )
        self.assertEqual(checkpoint["state_hash"], event["after_hash"])

        self.store.record_event("conversation_turn", data={"user_text": "hello"})
        self.store.checkpoint_clean_exit()
        checkpoint = json.loads(self.store.checkpoint_path.read_text())
        self.assertEqual(checkpoint["last_event_id"], self.store._events()[-1]["event_id"])
        self.assertEqual(checkpoint["state_hash"], _canonical_hash(checkpoint["state"]))

    def test_suggestion_requires_digital_todds_decision_and_uses_preferences(self):
        self.store.update_preferences(preferred_work=["integrity checks"])
        suggestion = self.store.add_suggestion("Run integrity checks on local state")
        self.assertEqual(self.store.state["work_queue"], [])
        task = self.store.review_suggestion(suggestion["msg_id"])
        self.assertEqual(task["source"], "digital_todd_adopted_suggestion")
        self.assertEqual(task["status"], "open")
        self.assertEqual(self.store.state["inbox"][0]["status"], "accepted_by_digital_todd")

        other = self.store.add_suggestion("Rewrite the interface")
        decision = self.store.review_suggestion(other["msg_id"])
        self.assertTrue(decision["declined"])

    def test_inbox_processing_constraints_and_question_reminder_cadence(self):
        question = self.store.ask_todd(
            "G001 evidence", "Should I probe the live database?"
        )
        self.store.add_inbox_message(
            "I need a day to think about this.",
            in_reply_to=question["question_id"],
            kind="reply",
        )
        self.store.add_inbox_message(
            "Do not interrupt me about Mall unless urgent.",
            kind="constraint",
            expires="2027-01-02T16:00:00+00:00",
        )
        result = self.store.process_cycle()
        self.assertEqual(len(result["inbox_processed"]), 2)
        self.assertEqual(self.store.state["outbox"][0]["status"], "deferred")
        self.assertEqual(self.store.state["constraints"][0]["status"], "active")
        constrained = self.store.ask_todd(
            "Mall status", "Should I ask you about Mall?"
        )
        self.assertEqual(constrained["status"], "deferred_by_constraint")

        self.clock.advance(hours=25)
        result = self.store.process_cycle()
        self.assertEqual(result["constraints_expired"], 1)
        self.assertEqual(self.store.state["outbox"][1]["status"], "open")
        self.assertEqual(len(result["reminders_due"]), 1)
        self.assertEqual(self.store.state["outbox"][0]["reminders_sent"], 1)
        self.clock.advance(hours=48)
        result = self.store.process_cycle()
        self.assertEqual(len(result["reminders_due"]), 2)
        self.assertEqual(self.store.state["outbox"][0]["status"], "blocked_on_todd")
        self.assertEqual(self.store.state["outbox"][0]["reminders_sent"], 2)

    def test_busy_request_can_be_deferred_queued_or_accepted_as_urgent(self):
        task = self.store.add_task("Inspect local evidence")
        self.store.update_task(task["task_id"], "working", notes="Reading G001")
        engine = ConversationEngine.__new__(ConversationEngine)
        engine._policy_allowed = lambda action: True
        engine._life_store = lambda: self.store
        engine._answer_impl = lambda message: f"answered: {message}"

        busy = engine._life_reply("Can you check this other item?")
        self.assertIn("Can this wait?", busy)
        deferred = engine._life_reply("no, finish first")
        self.assertIn("Recorded.", deferred)
        self.assertEqual(
            self.store.state["pending_requests"][-1]["status"],
            "waiting_for_work_completion",
        )

        self.store.update_task(task["task_id"], "working", notes="Continue")
        self.store.defer_todd_request("Tell me about the new report")
        queued = engine._life_reply("yes, when you can")
        self.assertIn("my own queue", queued)
        self.assertEqual(self.store.state["work_queue"][-1]["status"], "open")

        self.store.defer_todd_request("The building is losing power")
        urgent = engine._life_reply("urgent")
        self.assertIn("paused my work", urgent)
        self.assertEqual(self.store.current_task(), None)
        self.assertIn("answered: The building is losing power", urgent)

    def test_sync_includes_current_work_questions_and_waiting_requests(self):
        task = self.store.add_task("Check recent evidence")
        self.store.update_task(
            task["task_id"], "working", notes="Found a stale source",
            next_step="Verify the source",
        )
        question = self.store.ask_todd("Source age", "Should I re-check it?")
        self.store.defer_todd_request("Review this note later")
        text = self.store.sync_text()
        self.assertIn(task["intent"], text)
        self.assertIn("I did:", text)
        self.assertIn("Updated " + task["task_id"], text)
        self.assertIn(question["question_id"], text)
        self.assertIn("Review this note later", text)

    def test_raw_conversation_event_is_recorded_without_changing_life_snapshot(self):
        before = _canonical_hash(self.store.state)
        started = self.store.begin_conversation("todd", "Hello", "thread-1")
        self.assertEqual(started["type"], "conversation_started")
        self.assertEqual(started["data"]["user_text"], "Hello")
        event = self.store.record_conversation(
            "todd", "Hello", "Hi there", "thread-1",
            started_event_id=started["event_id"],
        )
        self.assertEqual(event["type"], "conversation_turn")
        self.assertEqual(event["data"]["user_text"], "Hello")
        self.assertEqual(event["data"]["assistant_text"], "Hi there")
        self.assertEqual(event["data"]["started_event_id"], started["event_id"])
        self.assertEqual(event["before_hash"], before)
        self.assertEqual(event["after_hash"], before)

    def test_engine_persists_todd_input_before_answer_but_not_guest_turns(self):
        class Thread:
            session_id = "thread-1"

            def add(self, *_args, **_kwargs):
                return None

        engine = ConversationEngine.__new__(ConversationEngine)
        engine._thread_route = ""
        engine._turn_notes = []
        engine._speaker_is_todd = lambda: True
        engine._life_store = lambda: self.store
        engine._thread = lambda: Thread()
        engine.remember_turn = lambda *_args: None

        def answer_impl(_message):
            events = self.store._events()
            self.assertEqual(events[-1]["type"], "conversation_started")
            return "grounded answer"

        engine._answer_impl = answer_impl
        self.assertEqual(engine.answer("What changed?"), "grounded answer")
        events = self.store._events()
        self.assertEqual(events[-1]["type"], "conversation_turn")
        self.assertEqual(
            events[-1]["data"]["started_event_id"],
            events[-2]["event_id"],
        )

        guest_engine = ConversationEngine.__new__(ConversationEngine)
        guest_engine._thread_route = ""
        guest_engine._turn_notes = []
        guest_engine._speaker_is_todd = lambda: False
        guest_engine._life_store = lambda: self.fail("guest must not access life store")
        guest_engine._thread = lambda: Thread()
        guest_engine.remember_turn = lambda *_args: None
        guest_engine._answer_impl = lambda _message: "guest answer"
        self.assertEqual(guest_engine.answer("Hello"), "guest answer")
        self.assertEqual(len(self.store._events()), len(events))

    def test_life_layer_capability_does_not_claim_autonomous_work(self):
        response = capability_answer("can you keep an event log and co-pilot sync?")
        self.assertIn("Partly.", response)
        self.assertIn("not autonomously executed", response)


if __name__ == "__main__":
    unittest.main()

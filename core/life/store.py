"""Append-only life events, recoverable checkpoints, and bilateral co-pilot state."""

import copy
import contextlib
import hashlib
import json
import os
import re
import tempfile
import threading
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from core.paths import dt_path

try:
    import fcntl
except ImportError:
    fcntl = None


_LOCK = threading.RLock()
_PRIORITIES = {"low", "normal", "high"}
_TASK_STATUSES = {"open", "working", "stuck", "deferred", "done"}


def _now():
    return datetime.now(timezone.utc).isoformat()


def _canonical_hash(value):
    raw = json.dumps(
        value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def _default_state():
    return {
        "schema_version": 1,
        "cycle_count": 0,
        "work_queue": [],
        "current_work": {"task_id": None},
        "preferences": {
            "preferred_work": [],
            "disliked_patterns": [],
            "learned_rhythms": "",
            "last_updated": None,
        },
        "inbox": [],
        "outbox": [],
        "pending_requests": [],
        "constraints": [],
        "agreements": [],
        "reflections": [],
        "last_sync_event_id": None,
        "updated_at": None,
    }


class LifeStore:
    def __init__(
        self,
        root=None,
        checkpoint_every=10,
        now_fn=None,
        events_path=None,
        checkpoint_path=None,
    ):
        self.root = Path(root or dt_path("data/life"))
        self.events_path = Path(events_path or dt_path("data/events/event_log.jsonl"))
        self.checkpoint_path = Path(
            checkpoint_path or dt_path("data/events/checkpoint.json")
        )
        self.state_path = self.root / "current_state.json"
        self.queue_path = self.root / "work_queue.jsonl"
        self.current_work_path = self.root / "current_work.json"
        self.preferences_path = self.root / "preferences.json"
        self.inbox_path = self.root / "inbox.jsonl"
        self.outbox_path = self.root / "outbox.jsonl"
        self.constraints_path = self.root / "constraints.jsonl"
        self.agreements_path = self.root / "agreements.jsonl"
        self.reflections_path = self.root / "reflections.jsonl"
        if (
            not isinstance(checkpoint_every, int)
            or isinstance(checkpoint_every, bool)
            or checkpoint_every < 1
        ):
            raise ValueError("checkpoint_every must be a positive integer.")
        self.checkpoint_every = checkpoint_every
        self.now_fn = now_fn or _now
        self.read_errors = []
        self.write_blocked = False
        self.recovery_status = "not_checked"
        self.state = self._load_state()
        self.recover()

    @contextlib.contextmanager
    def _write_lock(self):
        with _LOCK:
            if fcntl is None:
                yield
                return
            self.root.mkdir(parents=True, exist_ok=True)
            lock_path = self.root / ".life-state.lock"
            with lock_path.open("a", encoding="utf-8") as lock_file:
                fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
                try:
                    yield
                finally:
                    fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)

    def _refresh_under_lock(self):
        disk_state = self._load_state()
        if self.write_blocked:
            raise RuntimeError(
                "Life snapshot cannot be read safely; writes are blocked."
            )
        self.state = disk_state
        events = self._events()
        last_snapshot = next(
            (row["state_after"] for row in reversed(events) if "state_after" in row),
            None,
        )
        if last_snapshot is not None and _canonical_hash(disk_state) != _canonical_hash(last_snapshot):
            recovered = self.recover()
            if recovered["status"] not in ("verified", "recovered"):
                raise RuntimeError("Life snapshot could not be recovered from its event log.")

    def _load_state(self):
        if not self.state_path.exists():
            return _default_state()
        try:
            data = json.loads(self.state_path.read_text(encoding="utf-8"))
            if not isinstance(data, dict):
                raise ValueError("life state root must be a JSON object")
            state = _default_state()
            state.update(data)
            self._validate_state(state)
            return state
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            self.read_errors.append(f"state: {exc}")
            self.write_blocked = True
            return _default_state()

    @staticmethod
    def _validate_state(state):
        if not isinstance(state.get("work_queue"), list):
            raise ValueError("work_queue must be a list")
        for task in state["work_queue"]:
            if (
                not isinstance(task, dict)
                or not isinstance(task.get("task_id"), str)
                or task.get("status") not in _TASK_STATUSES
            ):
                raise ValueError("work queue contains an invalid task")
        if not isinstance(state.get("inbox"), list):
            raise ValueError("inbox must be a list")
        if not isinstance(state.get("outbox"), list):
            raise ValueError("outbox must be a list")
        for key in ("pending_requests", "constraints", "agreements", "reflections"):
            if not isinstance(state.get(key), list):
                raise ValueError(f"{key} must be a list")
        if not isinstance(state.get("preferences"), dict):
            raise ValueError("preferences must be an object")

    def _read_jsonl(self, path, verify_chain=False):
        if not path.exists():
            return []
        rows = []
        previous_hash = "GENESIS"
        try:
            with path.open("rb") as fh:
                for line_number, raw in enumerate(fh, start=1):
                    try:
                        row = json.loads(raw.decode("utf-8").strip())
                        if not isinstance(row, dict):
                            raise ValueError("record must be a JSON object")
                        if verify_chain:
                            if row.get("previous_event_hash") != previous_hash:
                                raise ValueError("previous event hash mismatch")
                            body = dict(row)
                            event_hash = body.pop("event_hash", None)
                            expected = _canonical_hash(body)
                            if event_hash != expected:
                                raise ValueError("event hash mismatch")
                            previous_hash = event_hash
                        rows.append(row)
                    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
                        raise RuntimeError(
                            f"Unreadable {path.name} line {line_number}: {exc}"
                        ) from exc
        except OSError as exc:
            raise RuntimeError(f"Unable to read {path}: {exc}") from exc
        return rows

    def _events(self):
        events = self._read_jsonl(self.events_path, verify_chain=True)
        previous_state_hash = _canonical_hash(_default_state())
        for event in events:
            if event.get("before_hash") != previous_state_hash:
                raise RuntimeError(
                    f"Life event state-hash discontinuity at {event.get('event_id')}."
                )
            after_hash = event.get("after_hash")
            if not isinstance(after_hash, str):
                raise RuntimeError(
                    f"Life event {event.get('event_id')} has no after_hash."
                )
            previous_state_hash = after_hash
        return events

    def _checkpoint(self):
        if not self.checkpoint_path.exists():
            return None
        try:
            checkpoint = json.loads(
                self.checkpoint_path.read_text(encoding="utf-8")
            )
            if not isinstance(checkpoint, dict):
                raise ValueError("checkpoint root must be an object")
            state = checkpoint.get("state")
            if not isinstance(state, dict):
                raise ValueError("checkpoint is missing its recovery state")
            if checkpoint.get("state_hash") != _canonical_hash(state):
                raise ValueError("checkpoint state hash mismatch")
            return checkpoint
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            raise RuntimeError(f"Life checkpoint is unreadable: {exc}") from exc

    def recover(self):
        """Verify snapshot/checkpoint and replay state snapshots from the event log."""
        try:
            events = self._events()
            checkpoint = self._checkpoint()
        except RuntimeError as exc:
            self.read_errors.append(str(exc))
            self.write_blocked = True
            self.recovery_status = "degraded"
            return {
                "status": "degraded",
                "error": str(exc),
                "state_hash": _canonical_hash(self.state),
            }

        current_hash = _canonical_hash(self.state)
        if checkpoint:
            checkpoint_event = next(
                (
                    row for row in events
                    if row["event_id"] == checkpoint.get("last_event_id")
                ),
                None,
            ) if checkpoint.get("last_event_id") else None
            if (
                checkpoint.get("last_event_id")
                and (
                    checkpoint_event is None
                    or checkpoint_event.get("after_hash")
                    != checkpoint.get("state_hash")
                )
            ):
                self.write_blocked = True
                self.recovery_status = "degraded"
                return {
                    "status": "degraded",
                    "error": "checkpoint does not match its event-log position",
                    "state_hash": current_hash,
                }
        latest_snapshot = None
        latest_snapshot_event = None
        for event in events:
            snapshot = event.get("state_after")
            if snapshot is not None:
                if not isinstance(snapshot, dict):
                    self.write_blocked = True
                    self.recovery_status = "degraded"
                    return {
                        "status": "degraded",
                        "error": "event state snapshot is not an object",
                        "state_hash": current_hash,
                    }
                if event.get("after_hash") != _canonical_hash(snapshot):
                    self.write_blocked = True
                    self.recovery_status = "degraded"
                    return {
                        "status": "degraded",
                        "error": "event snapshot hash mismatch",
                        "state_hash": current_hash,
                    }
                latest_snapshot = snapshot
                latest_snapshot_event = event

        expected_hash = (
            _canonical_hash(latest_snapshot)
            if latest_snapshot is not None else _canonical_hash(_default_state())
        )
        if current_hash == expected_hash:
            self.recovery_status = "verified"
            return {
                "status": "verified",
                "last_event_id": events[-1]["event_id"] if events else None,
                "state_hash": current_hash,
            }

        recovery_state = latest_snapshot or (
            checkpoint.get("state") if checkpoint else None
        )
        if recovery_state is None:
            if self.state_path.exists() or checkpoint is not None:
                self.write_blocked = True
                self.recovery_status = "degraded"
                return {
                    "status": "degraded",
                    "error": "snapshot differs, but there are no replayable state events",
                    "state_hash": current_hash,
                }
            self.state = _default_state()
        else:
            try:
                self._validate_state(recovery_state)
            except ValueError as exc:
                self.write_blocked = True
                self.recovery_status = "degraded"
                return {
                    "status": "degraded",
                    "error": f"replayed state is invalid: {exc}",
                    "state_hash": current_hash,
                }
            self.state = copy.deepcopy(recovery_state)

        self.write_blocked = False
        try:
            self._save_snapshot()
            self._write_state_views()
            self._write_checkpoint(
                events[-1]["event_id"] if events else None,
                cycles_since_checkpoint=0,
            )
        except OSError as exc:
            self.write_blocked = True
            self.read_errors.append(f"recovery write failed: {exc}")
            self.recovery_status = "degraded"
            return {
                "status": "degraded",
                "error": str(exc),
                "state_hash": _canonical_hash(self.state),
            }

        self.recovery_status = "recovered"
        return {
            "status": "recovered",
            "last_event_id": (
                (
                    latest_snapshot_event["event_id"]
                    if latest_snapshot_event
                    else checkpoint.get("last_event_id") if checkpoint else None
                )
            ),
            "state_hash": _canonical_hash(self.state),
        }

    def _ensure_writable(self):
        if self.write_blocked:
            raise RuntimeError(
                "Life state is degraded; writes are blocked to preserve the "
                "original event history and snapshot."
            )

    def _save_snapshot(self):
        self.root.mkdir(parents=True, exist_ok=True)
        fd, temp_path = tempfile.mkstemp(
            dir=str(self.root), prefix=".life-state-", text=True
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(
                    self.state, fh, sort_keys=True, ensure_ascii=False, indent=2
                )
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(temp_path, self.state_path)
        except Exception:
            try:
                os.unlink(temp_path)
            except OSError:
                pass
            raise

    def _append_raw_event(
        self,
        event_type,
        actor,
        subject,
        before_hash,
        after_hash,
        note,
        data=None,
        state_after=None,
    ):
        events = self._events()
        previous = events[-1]["event_hash"] if events else "GENESIS"
        event = {
            "event_id": f"evt_{len(events) + 1:06d}",
            "ts": self.now_fn(),
            "type": event_type,
            "actor": actor,
            "subject": subject,
            "before_hash": before_hash,
            "after_hash": after_hash,
            "note": str(note or "")[:2000],
            "data": data or {},
            "previous_event_hash": previous,
        }
        if state_after is not None:
            event["state_after"] = state_after
        event["event_hash"] = _canonical_hash(event)
        self.events_path.parent.mkdir(parents=True, exist_ok=True)
        with self.events_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n")
            fh.flush()
            os.fsync(fh.fileno())
        return event

    def _commit(self, event_type, actor, subject, note, data, mutate):
        with self._write_lock():
            self._ensure_writable()
            self._refresh_under_lock()
            before_state = copy.deepcopy(self.state)
            before_hash = _canonical_hash(before_state)
            after_state = copy.deepcopy(before_state)
            mutate(after_state)
            after_state["updated_at"] = self.now_fn()
            after_hash = _canonical_hash(after_state)
            event = self._append_raw_event(
                event_type=event_type,
                actor=actor,
                subject=subject,
                before_hash=before_hash,
                after_hash=after_hash,
                note=note,
                data=data,
                state_after=after_state,
            )
            self.state = after_state
            try:
                self._save_snapshot()
                self._write_state_views()
                self._append_projection(event)
            except OSError:
                self.write_blocked = True
                self.recovery_status = "degraded"
                raise
            return event

    def record_event(self, event_type, actor="digital_todd", subject="", note="", data=None):
        """Append a raw event (conversation, learning, correction or other observation)."""
        with self._write_lock():
            self._ensure_writable()
            self._refresh_under_lock()
            state_hash = _canonical_hash(self.state)
            return self._append_raw_event(
                event_type=event_type,
                actor=actor,
                subject=subject,
                before_hash=state_hash,
                after_hash=state_hash,
                note=note,
                data=data,
            )

    def _atomic_json(self, path, value):
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, temp_path = tempfile.mkstemp(
            dir=str(path.parent), prefix=".life-view-", text=True
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(value, fh, sort_keys=True, ensure_ascii=False, indent=2)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(temp_path, path)
        except Exception:
            try:
                os.unlink(temp_path)
            except OSError:
                pass
            raise

    def _write_state_views(self):
        self._atomic_json(
            self.current_work_path,
            self.state.get("current_work") or {"task_id": None},
        )
        self._atomic_json(self.preferences_path, self.state["preferences"])

    def _append_projection_row(self, path, event, row, projection_id=None):
        path.parent.mkdir(parents=True, exist_ok=True)
        key = projection_id or event["event_id"]
        if path.exists():
            with path.open("rb") as fh:
                for raw in fh:
                    try:
                        existing = json.loads(raw.decode("utf-8"))
                    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                        raise RuntimeError(
                            f"Projection {path.name} is unreadable; original data was preserved."
                        ) from exc
                    if isinstance(existing, dict) and existing.get(
                        "projection_id", existing.get("event_id")
                    ) == key:
                        return
        projected = dict(row)
        projected["event_id"] = event["event_id"]
        if projection_id:
            projected["projection_id"] = projection_id
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(projected, ensure_ascii=False) + "\n")
            fh.flush()
            os.fsync(fh.fileno())

    def _append_projection(self, event):
        etype = event["type"]
        data = event.get("data", {})
        state_after = event.get("state_after") or self.state
        if etype == "work_created":
            self._append_projection_row(self.queue_path, event, data["task"])
        elif etype == "todd_request_queued":
            self._append_projection_row(self.queue_path, event, data["task"])
        elif etype == "work_status_changed":
            for task_id in data.get("changed_task_ids", [event["subject"]]):
                task = next(
                    row for row in state_after["work_queue"]
                    if row["task_id"] == task_id
                )
                self._append_projection_row(
                    self.queue_path,
                    event,
                    task,
                    projection_id=(
                        f"{event['event_id']}:{task_id}"
                        if task_id != event["subject"] else None
                    ),
                )
        elif etype == "inbox_message_received":
            self._append_projection_row(self.inbox_path, event, data["message"])
        elif etype in ("inbox_message_processed", "inbox_priority_set"):
            message = next(
                row for row in state_after["inbox"]
                if row["msg_id"] == event["subject"]
            )
            self._append_projection_row(self.inbox_path, event, message)
            for question in state_after["outbox"]:
                if question.get("question_id") == message.get("in_reply_to"):
                    self._append_projection_row(self.outbox_path, event, question)
            constraint = data.get("constraint")
            if constraint:
                self._append_projection_row(self.constraints_path, event, constraint)
        elif etype == "suggestion_decision":
            message = next(
                row for row in state_after["inbox"]
                if row["msg_id"] == event["subject"]
            )
            self._append_projection_row(self.inbox_path, event, message)
            task = event.get("data", {}).get("task")
            if task:
                self._append_projection_row(self.queue_path, event, task)
        elif etype == "question_asked":
            self._append_projection_row(self.outbox_path, event, data["question"])
        elif etype == "question_reminder_due":
            question = next(
                row for row in state_after["outbox"]
                if row["question_id"] == event["subject"]
            )
            self._append_projection_row(self.outbox_path, event, question)
        elif etype == "constraint_expired":
            constraint = next(
                row for row in state_after["constraints"]
                if row["constraint_id"] == event["subject"]
            )
            self._append_projection_row(self.constraints_path, event, constraint)
            for question_id in data.get("released_questions", []):
                question = next(
                    q for q in state_after["outbox"]
                    if q["question_id"] == question_id
                )
                self._append_projection_row(
                    self.outbox_path,
                    event,
                    question,
                    projection_id=f"{event['event_id']}:{question_id}",
                )
        elif etype == "agreement_recorded":
            self._append_projection_row(self.agreements_path, event, data["agreement"])
        elif etype == "reflection_written":
            self._append_projection_row(self.reflections_path, event, data["reflection"])

    def begin_conversation(self, speaker, message, session_id=None):
        return self.record_event(
            "conversation_started",
            actor=str(speaker or "unknown"),
            subject=session_id or "conversation",
            note="Conversation turn started; the input is durable before generation.",
            data={
                "user_text": str(message),
                "session_id": session_id,
            },
        )

    def record_conversation(
        self, speaker, message, response, session_id=None, started_event_id=None
    ):
        return self.record_event(
            "conversation_turn",
            actor=str(speaker or "unknown"),
            subject=session_id or "conversation",
            note="Conversation turn completed.",
            data={
                "user_text": str(message),
                "assistant_text": str(response),
                "started_event_id": started_event_id,
                "session_id": session_id,
            },
        )

    def add_task(
        self,
        intent,
        source="digital_todd",
        priority="normal",
        notes="",
        source_refs=None,
    ):
        intent = str(intent or "").strip()
        if not intent:
            raise ValueError("Task intent is required.")
        if priority not in _PRIORITIES:
            raise ValueError("Priority must be low, normal, or high.")
        task = {
            "task_id": "task_" + uuid.uuid4().hex[:8],
            "created": self.now_fn(),
            "intent": intent[:1000],
            "status": "open",
            "priority": priority,
            "notes": str(notes or "")[:2000],
            "source": source,
            "source_refs": list(source_refs or []),
            "history": [],
        }

        def mutate(state):
            state["work_queue"].append(task)

        self._commit(
            "work_created", actor="digital_todd", subject=task["task_id"],
            note="Digital Todd recorded its own work item.",
            data={"task": task}, mutate=mutate,
        )
        return task

    def add_suggestion(self, content, source="todd"):
        content = str(content or "").strip()
        if not content:
            raise ValueError("Suggestion content is required.")
        message = {
            "msg_id": "msg_" + uuid.uuid4().hex[:8],
            "ts": self.now_fn(),
            "from": source,
            "kind": "suggestion",
            "content": content[:2000],
            "status": "awaiting_digital_todd",
        }

        def mutate(state):
            state["inbox"].append(message)

        self._commit(
            "inbox_message_received", actor=source, subject=message["msg_id"],
            note="Suggestion received for Digital Todd's consideration.",
            data={"message": message}, mutate=mutate,
        )
        return message

    def review_suggestion(self, message_id):
        message = next(
            (
                row for row in self.state["inbox"]
                if row.get("msg_id") == message_id
                and row.get("status") == "awaiting_digital_todd"
            ),
            None,
        )
        if message is None:
            return None
        preferred = [
            str(item).casefold()
            for item in self.state["preferences"].get("preferred_work", [])
        ]
        suggestion = str(message["content"]).casefold()
        aligned = any(
            item and item in suggestion for item in preferred
        )
        task = None
        if aligned:
            task = {
                "task_id": "task_" + uuid.uuid4().hex[:8],
                "created": self.now_fn(),
                "intent": message["content"],
                "status": "open",
                "priority": "normal",
                "notes": "",
                "source": "digital_todd_adopted_suggestion",
                "source_refs": [message_id],
                "history": [],
            }

        def mutate(state):
            item = next(row for row in state["inbox"] if row["msg_id"] == message_id)
            item["status"] = "accepted_by_digital_todd" if aligned else "declined_by_digital_todd"
            item["decision_reason"] = (
                "aligned with a recorded work preference"
                if aligned else "not aligned with a recorded work preference"
            )
            item["decided_at"] = self.now_fn()
            if task:
                state["work_queue"].append(task)

        self._commit(
            "suggestion_decision", actor="digital_todd", subject=message_id,
            note="Digital Todd independently reviewed a Todd suggestion.",
            data={
                "accepted": aligned,
                "reason": "preference_match" if aligned else "no_preference_match",
                "task": task,
            },
            mutate=mutate,
        )
        return task if task else {
            "declined": True,
            "message_id": message_id,
            "reason": "not aligned with a recorded work preference",
        }

    def decide_suggestion(self, message_id, accept, reason=""):
        if not isinstance(accept, bool):
            raise ValueError("accept must be a boolean decision.")
        message = next(
            (
                row for row in self.state["inbox"]
                if row.get("msg_id") == message_id
                and row.get("status") == "awaiting_digital_todd"
            ),
            None,
        )
        if message is None:
            return None
        task = None
        if accept:
            task = {
                "task_id": "task_" + uuid.uuid4().hex[:8],
                "created": self.now_fn(),
                "intent": message["content"],
                "status": "open",
                "priority": "normal",
                "notes": "",
                "source": "accepted_todd_suggestion",
                "source_refs": [message_id],
                "history": [],
            }

        def mutate(state):
            for row in state["inbox"]:
                if row.get("msg_id") == message_id:
                    row["status"] = "accepted_by_digital_todd" if accept else "declined_by_digital_todd"
                    row["decision_reason"] = str(reason or "")[:500]
                    row["decided_at"] = self.now_fn()
                    break
            if task:
                state["work_queue"].append(task)

        self._commit(
            "suggestion_decision", actor="digital_todd", subject=message_id,
            note="Digital Todd decided whether to adopt a Todd suggestion.",
            data={"accepted": accept, "reason": reason, "task": task},
            mutate=mutate,
        )
        return task if accept else {"declined": True, "message_id": message_id}

    def update_task(self, task_id, status, notes=None, next_step=None):
        if status not in _TASK_STATUSES:
            raise ValueError("Invalid task status.")
        found = next(
            (row for row in self.state["work_queue"] if row["task_id"] == task_id),
            None,
        )
        if found is None:
            return None
        before = found["status"]
        previous_current_id = (
            (self.state.get("current_work") or {}).get("task_id")
            if status == "working" else None
        )
        changed_task_ids = [task_id]
        if previous_current_id and previous_current_id != task_id:
            changed_task_ids.append(previous_current_id)

        def mutate(state):
            task = next(row for row in state["work_queue"] if row["task_id"] == task_id)
            transition = {
                "ts": self.now_fn(),
                "from": task["status"],
                "to": status,
                "actor": "digital_todd",
            }
            if notes is not None:
                transition["notes"] = str(notes)[:2000]
                task["notes"] = str(notes)[:2000]
            task.setdefault("history", []).append(transition)
            task["status"] = status
            task["updated"] = self.now_fn()
            if status == "working":
                task.setdefault("started_at", self.now_fn())
            if status == "done":
                task["completed_at"] = self.now_fn()
                for request in state.get("pending_requests", []):
                    if (
                        request.get("status") == "waiting_for_work_completion"
                        and request.get("waiting_for_task_id") == task_id
                    ):
                        request["status"] = "ready_for_sync"
                        request["ready_at"] = self.now_fn()
            if status == "stuck":
                task["stuck_reason"] = str(notes or "")[:500]
            current = state.get("current_work") or {"task_id": None}
            if status == "working":
                previous_id = (state.get("current_work") or {}).get("task_id")
                if previous_id and previous_id != task_id:
                    prior = next(
                        row for row in state["work_queue"]
                        if row["task_id"] == previous_id
                    )
                    prior.setdefault("history", []).append({
                        "ts": self.now_fn(),
                        "from": "working",
                        "to": "deferred",
                        "actor": "digital_todd",
                        "notes": "Paused to focus on another co-pilot work item.",
                    })
                    prior["status"] = "deferred"
                    prior["updated"] = self.now_fn()
                current.update({
                    "task_id": task_id,
                    "since": self.now_fn(),
                    "progress": str(notes or task.get("notes", ""))[:2000],
                    "next_step": str(next_step or "")[:1000],
                    "eta": "unknown",
                })
                state["current_work"] = current
            elif current.get("task_id") == task_id:
                state["current_work"] = {"task_id": None}

        self._commit(
            "work_status_changed", actor="digital_todd", subject=task_id,
            note=f"Work status changed from {before} to {status}.",
            data={
                "status": status,
                "notes": notes,
                "next_step": next_step,
                "changed_task_ids": changed_task_ids,
            },
            mutate=mutate,
        )
        return next(row for row in self.state["work_queue"] if row["task_id"] == task_id)

    def update_preferences(self, preferred_work=None, disliked_patterns=None, learned_rhythms=None):
        def mutate(state):
            prefs = state["preferences"]
            if preferred_work is not None:
                prefs["preferred_work"] = list(dict.fromkeys(
                    [str(value)[:200] for value in preferred_work]
                ))
            if disliked_patterns is not None:
                prefs["disliked_patterns"] = list(dict.fromkeys(
                    [str(value)[:200] for value in disliked_patterns]
                ))
            if learned_rhythms is not None:
                prefs["learned_rhythms"] = str(learned_rhythms)[:1000]
            prefs["last_updated"] = self.now_fn()

        self._commit(
            "preferences_updated", actor="digital_todd", subject="preferences",
            note="Digital Todd updated self-observed preferences.",
            data={
                "preferred_work": preferred_work,
                "disliked_patterns": disliked_patterns,
                "learned_rhythms": learned_rhythms,
            },
            mutate=mutate,
        )
        return self.state["preferences"]

    def note_request(self, content, priority="normal"):
        """Record Todd's request as an inbox item, not as a dictated task."""
        if priority not in _PRIORITIES:
            raise ValueError("Priority must be low, normal, or high.")
        message = self.add_inbox_message(
            content,
            kind="suggestion",
            source="todd",
        )
        def mutate(state):
            row = next(item for item in state["inbox"] if item["msg_id"] == message["msg_id"])
            row["priority"] = priority

        self._commit(
            "inbox_priority_set", actor="digital_todd", subject=message["msg_id"],
            note="Priority was recorded for Todd's suggestion.",
            data={"priority": priority}, mutate=mutate,
        )
        return message

    def pause_current_work(self, reason):
        task = self.current_task()
        if task is None:
            return None
        return self.update_task(
            task["task_id"],
            "deferred",
            notes=f"Paused for an urgent co-pilot request: {str(reason)[:500]}",
        )

    def defer_todd_request(self, content):
        content = str(content or "").strip()
        if not content:
            raise ValueError("Request content is required.")
        request = {
            "request_id": "req_" + uuid.uuid4().hex[:8],
            "ts": self.now_fn(),
            "from": "todd",
            "content": content[:3000],
            "status": "waiting_for_digital_todd",
        }

        def mutate(state):
            state["pending_requests"].append(request)

        self._commit(
            "todd_request_deferred", actor="digital_todd",
            subject=request["request_id"],
            note="Request saved for negotiation while Digital Todd is busy.",
            data={"request": request}, mutate=mutate,
        )
        return request

    def interrupt_for_urgent_request(self, content=None):
        task = self.current_task()
        pending = next(
            (
                row for row in reversed(self.state.get("pending_requests", []))
                if row.get("status") == "waiting_for_digital_todd"
            ),
            None,
        )
        if content and pending is None:
            pending = self.defer_todd_request(content)
        if pending is None:
            return None, None
        if task:
            self.update_task(
                task["task_id"],
                "deferred",
                notes="Paused to honor Todd's high-priority request.",
            )

        def mutate(state):
            row = next(
                item for item in state["pending_requests"]
                if item["request_id"] == pending["request_id"]
            )
            row["status"] = "urgent_accepted"
            row["accepted_at"] = self.now_fn()

        self._commit(
            "urgent_request_accepted", actor="digital_todd",
            subject=pending["request_id"],
            note="Digital Todd chose to pause current work for an urgent request.",
            data={"paused_task_id": task["task_id"] if task else None},
            mutate=mutate,
        )
        return pending["content"], task

    def confirm_wait_for_work(self):
        pending = next(
            (
                row for row in reversed(self.state.get("pending_requests", []))
                if row.get("status") == "waiting_for_digital_todd"
            ),
            None,
        )
        if pending is None:
            return None

        def mutate(state):
            row = next(
                item for item in state["pending_requests"]
                if item["request_id"] == pending["request_id"]
            )
            row["status"] = "waiting_for_work_completion"
            row["todd_confirmed_at"] = self.now_fn()
            current = self.current_task()
            row["waiting_for_task_id"] = (
                current["task_id"] if current else None
            )

        self._commit(
            "todd_confirmed_defer", actor="todd",
            subject=pending["request_id"],
            note="Todd confirmed the request can wait for current work.",
            data={"request_id": pending["request_id"]}, mutate=mutate,
        )
        return pending

    def queue_deferred_request_as_work(self):
        pending = next(
            (
                row for row in reversed(self.state.get("pending_requests", []))
                if row.get("status") == "waiting_for_digital_todd"
            ),
            None,
        )
        if pending is None:
            return None, None
        task = {
            "task_id": "task_" + uuid.uuid4().hex[:8],
            "created": self.now_fn(),
            "intent": pending["content"][:1000],
            "status": "open",
            "priority": "normal",
            "notes": "Accepted by Digital Todd for its own queue after Todd said it can wait.",
            "source": "digital_todd_accepted_todd_request",
            "source_refs": [pending["request_id"]],
            "history": [],
        }

        def mutate(state):
            request = next(
                item for item in state["pending_requests"]
                if item["request_id"] == pending["request_id"]
            )
            request["status"] = "queued_as_work"
            request["queued_at"] = self.now_fn()
            request["task_id"] = task["task_id"]
            state["work_queue"].append(task)

        self._commit(
            "todd_request_queued",
            actor="digital_todd",
            subject=pending["request_id"],
            note="Digital Todd chose to add a deferred request to its own work queue.",
            data={"request_id": pending["request_id"], "task": task},
            mutate=mutate,
        )
        return pending, task

    def add_reflection(self, reflection):
        reflection = str(reflection or "").strip()
        if not reflection:
            raise ValueError("Reflection text is required.")
        entry = {"ts": self.now_fn(), "reflection": reflection[:3000]}

        def mutate(state):
            state["reflections"].append(entry)

        self._commit(
            "reflection_written", actor="digital_todd", subject="reflection",
            note="Digital Todd wrote a private reflection.",
            data={"reflection": entry}, mutate=mutate,
        )
        return entry

    def ask_todd(
        self, subject, question, context=None, what_would_resolve_it="",
        priority="normal", source_refs=None,
    ):
        if priority not in _PRIORITIES:
            raise ValueError("Priority must be low, normal, or high.")
        if not str(subject or "").strip() or not str(question or "").strip():
            raise ValueError("Question subject and text are required.")
        asked_text = f"{subject} {question}".casefold()
        quiet_constraint = None
        if priority != "high":
            for constraint in self.state.get("constraints", []):
                if constraint.get("status") != "active":
                    continue
                content = constraint.get("content", "").casefold()
                if not any(
                    phrase in content
                    for phrase in (
                        "don't bug me about",
                        "do not bug me about",
                        "don't ask me about",
                        "do not ask me about",
                        "do not interrupt me about",
                    )
                ):
                    continue
                match = re.search(r"\babout\s+([^,.]+)", content)
                if not match:
                    continue
                topic = re.split(
                    r"\b(?:unless|until|when|if)\b",
                    match.group(1),
                    maxsplit=1,
                )[0].strip()
                if topic and topic in asked_text:
                    quiet_constraint = constraint
                    break
        row = {
            "question_id": "q_" + uuid.uuid4().hex[:8],
            "ts": self.now_fn(),
            "subject": str(subject)[:500],
            "question": str(question)[:3000],
            "context": [str(item)[:1000] for item in (context or [])][:20],
            "what_would_resolve_it": str(what_would_resolve_it)[:1000],
            "priority": priority,
            "source_refs": [str(item)[:200] for item in (source_refs or [])][:30],
            "status": (
                "deferred_by_constraint" if quiet_constraint else "open"
            ),
            "constraint_id": (
                quiet_constraint["constraint_id"] if quiet_constraint else None
            ),
            "reminders_sent": 0,
            "next_reminder_at": (
                datetime.fromisoformat(self.now_fn().replace("Z", "+00:00"))
                + timedelta(hours=24)
            ).isoformat() if quiet_constraint is None else None,
        }

        def mutate(state):
            state["outbox"].append(row)

        self._commit(
            "question_asked", actor="digital_todd", subject=row["question_id"],
            note="Digital Todd asked Todd for a decision.",
            data={"question": row}, mutate=mutate,
        )
        return row

    def add_inbox_message(
        self, content, in_reply_to=None, kind="note", expires=None, source="todd"
    ):
        if kind not in ("reply", "note", "constraint", "suggestion"):
            raise ValueError("Inbox kind must be reply, note, constraint, or suggestion.")
        content = str(content or "").strip()
        if not content:
            raise ValueError("Inbox content is required.")
        if expires is not None:
            if not isinstance(expires, str):
                raise ValueError("Constraint expiry must be an ISO-8601 timestamp.")
            try:
                datetime.fromisoformat(expires.replace("Z", "+00:00"))
            except ValueError as exc:
                raise ValueError(
                    "Constraint expiry must be an ISO-8601 timestamp."
                ) from exc
        message = {
            "msg_id": "m_" + uuid.uuid4().hex[:8],
            "ts": self.now_fn(),
            "from": source,
            "in_reply_to": in_reply_to,
            "kind": kind,
            "content": content[:3000],
            "expires": expires,
            "status": "unprocessed",
        }

        def mutate(state):
            state["inbox"].append(message)

        self._commit(
            "inbox_message_received", actor=source, subject=message["msg_id"],
            note="Message entered Digital Todd's inbox.",
            data={"message": message}, mutate=mutate,
        )
        return message

    def _process_inbox(self):
        processed = []
        pending = [row for row in self.state["inbox"] if row.get("status") == "unprocessed"]
        for message in pending:
            kind = message.get("kind")
            qid = message.get("in_reply_to")
            matched_question = next(
                (q for q in self.state["outbox"] if q["question_id"] == qid),
                None,
            ) if qid else None
            deferred = bool(
                kind == "reply"
                and matched_question
                and any(
                    marker in message["content"].casefold()
                    for marker in (
                        "tomorrow", "need a day", "defer", "later",
                        "think about this", "not now",
                    )
                )
            )
            constraint = None
            if kind == "constraint" or message.get("expires"):
                constraint = {
                    "constraint_id": "c_" + uuid.uuid4().hex[:8],
                    "ts": self.now_fn(),
                    "from": message["from"],
                    "content": message["content"],
                    "expires": message.get("expires"),
                    "status": "active",
                    "source_message_id": message["msg_id"],
                }

            def mutate(
                state,
                message=message,
                matched_question=matched_question,
                deferred=deferred,
                constraint=constraint,
            ):
                item = next(row for row in state["inbox"] if row["msg_id"] == message["msg_id"])
                item["status"] = "processed"
                item["processed_at"] = self.now_fn()
                if matched_question and kind == "reply":
                    question = next(
                        q for q in state["outbox"]
                        if q["question_id"] == matched_question["question_id"]
                    )
                    if deferred:
                        question["status"] = "deferred"
                        question["deferred_at"] = self.now_fn()
                        question["reminders_sent"] = 0
                        question["next_reminder_at"] = (
                            datetime.fromisoformat(self.now_fn().replace("Z", "+00:00"))
                            + timedelta(hours=24)
                        ).isoformat()
                        question["defer_response"] = message["content"]
                    else:
                        question["status"] = "resolved"
                        question["resolved_at"] = self.now_fn()
                        question["resolution"] = message["content"]
                if constraint:
                    state["constraints"].append(constraint)

            self._commit(
                "inbox_message_processed", actor="digital_todd",
                subject=message["msg_id"],
                note="Digital Todd processed an inbox message.",
                data={
                    "message_id": message["msg_id"],
                    "kind": kind,
                    "in_reply_to": qid,
                    "constraint": constraint,
                },
                mutate=mutate,
            )
            processed.append(message["msg_id"])
        return processed

    def _expire_constraints(self, now):
        expired = [
            row for row in self.state["constraints"]
            if row.get("status") == "active"
            and row.get("expires")
            and self._is_due(row["expires"], now)
        ]
        for constraint in expired:
            released_questions = [
                question["question_id"]
                for question in self.state["outbox"]
                if question.get("status") == "deferred_by_constraint"
                and question.get("constraint_id") == constraint["constraint_id"]
            ]

            def mutate(state, constraint=constraint):
                row = next(
                    c for c in state["constraints"]
                    if c["constraint_id"] == constraint["constraint_id"]
                )
                row["status"] = "inactive"
                row["expired_at"] = now
                for question in state["outbox"]:
                    if (
                        question.get("status") == "deferred_by_constraint"
                        and question.get("constraint_id") == constraint["constraint_id"]
                    ):
                        question["status"] = "open"
                        question["constraint_released_at"] = now
                        question["next_reminder_at"] = (
                            datetime.fromisoformat(now.replace("Z", "+00:00"))
                            + timedelta(hours=24)
                        ).isoformat()

            self._commit(
                "constraint_expired", actor="digital_todd",
                subject=constraint["constraint_id"],
                note="Standing constraint expired.",
                data={
                    "constraint_id": constraint["constraint_id"],
                    "released_questions": released_questions,
                },
                mutate=mutate,
            )
        return len(expired)

    @staticmethod
    def _is_due(value, now):
        try:
            expires = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
            current = datetime.fromisoformat(str(now).replace("Z", "+00:00"))
            if expires.tzinfo is None:
                expires = expires.replace(tzinfo=timezone.utc)
            if current.tzinfo is None:
                current = current.replace(tzinfo=timezone.utc)
            return expires <= current
        except ValueError:
            return False

    def _process_question_reminders(self, now):
        changed = []
        for question in list(self.state["outbox"]):
            if question.get("status") not in ("open", "awaiting_todd", "deferred"):
                continue
            reminder_count = int(question.get("reminders_sent", 0))
            if reminder_count >= 2:
                continue
            due_at = question.get("next_reminder_at")
            if not due_at or not self._is_due(due_at, now):
                continue
            next_count = reminder_count + 1

            def mutate(state, question=question, next_count=next_count):
                row = next(
                    q for q in state["outbox"]
                    if q["question_id"] == question["question_id"]
                )
                row["reminders_sent"] = next_count
                row["last_reminder_at"] = now
                row["status"] = "awaiting_todd"
                if next_count == 1:
                    row["next_reminder_at"] = (
                        datetime.fromisoformat(now.replace("Z", "+00:00"))
                        + timedelta(hours=48)
                    ).isoformat()
                else:
                    row["status"] = "blocked_on_todd"
                    row["next_reminder_at"] = None

            self._commit(
                "question_reminder_due", actor="digital_todd",
                subject=question["question_id"],
                note="A due question reminder was recorded without sending external notification.",
                data={"reminder_number": next_count},
                mutate=mutate,
            )
            changed.append(question["question_id"])
        return changed

    def process_cycle(self, cycle_id=None):
        self._ensure_writable()
        processed = self._process_inbox()
        now = self.now_fn()
        expired = self._expire_constraints(now)
        reminders = self._process_question_reminders(now)

        def mutate(state):
            state["cycle_count"] = int(state.get("cycle_count", 0)) + 1

        event = self._commit(
            "cycle_complete", actor="digital_todd",
            subject=cycle_id or f"cycle_{self.state.get('cycle_count', 0) + 1:06d}",
            note="Life cycle completed; inbox, constraints, and questions checked.",
            data={
                "inbox_processed": processed,
                "constraints_expired": expired,
                "reminders_due": reminders,
            },
            mutate=mutate,
        )
        cycles_since_checkpoint = self.state["cycle_count"] % self.checkpoint_every
        if self.state["cycle_count"] % self.checkpoint_every == 0:
            self._write_checkpoint(event["event_id"], cycles_since_checkpoint)
        return {
            "cycle_id": event["subject"],
            "event_id": event["event_id"],
            "cycle_count": self.state["cycle_count"],
            "inbox_processed": processed,
            "constraints_expired": expired,
            "reminders_due": reminders,
            "checkpoint_written": self.state["cycle_count"] % self.checkpoint_every == 0,
        }

    def _write_checkpoint(self, last_event_id, cycles_since_checkpoint):
        self.checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
        latest_seq = int(last_event_id.split("_")[1]) if last_event_id else 0
        checkpoint = {
            "checkpoint_id": f"ckpt_{latest_seq:06d}",
            "ts": self.now_fn(),
            "last_event_id": last_event_id,
            "state_hash": _canonical_hash(self.state),
            "cycles_since_ckpt": cycles_since_checkpoint,
            "state": self.state,
        }
        fd, temp_path = tempfile.mkstemp(
            dir=str(self.checkpoint_path.parent),
            prefix=".checkpoint-",
            text=True,
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(checkpoint, fh, sort_keys=True, ensure_ascii=False, indent=2)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(temp_path, self.checkpoint_path)
        except Exception:
            try:
                os.unlink(temp_path)
            except OSError:
                pass
            raise

    def checkpoint_clean_exit(self):
        self._ensure_writable()
        events = self._events()
        last_event_id = events[-1]["event_id"] if events else None
        self._write_checkpoint(last_event_id, 0)
        return self.checkpoint_path

    def current_task(self):
        task_id = (self.state.get("current_work") or {}).get("task_id")
        return next(
            (row for row in self.state["work_queue"] if row["task_id"] == task_id),
            None,
        )

    def add_agreement(self, subject, what_we_agreed, who_asked="both", terms=""):
        agreement = {
            "agreement_id": "a_" + uuid.uuid4().hex[:8],
            "ts": self.now_fn(),
            "subject": str(subject)[:500],
            "what_we_agreed": str(what_we_agreed)[:2000],
            "who_asked": who_asked,
            "terms": str(terms)[:1000],
        }

        def mutate(state):
            state["agreements"].append(agreement)

        self._commit(
            "agreement_recorded", actor="both", subject=agreement["agreement_id"],
            note="A shared agreement was recorded.",
            data={"agreement": agreement}, mutate=mutate,
        )
        return agreement

    def sync_text(self):
        brief = self.sync_brief()
        lines = ["Co-pilot sync:"]
        if brief["since"]:
            lines.append(f"Since last sync ({brief['since']}):")
        if brief["activity"]:
            lines.append("I did:")
            for item in brief["activity"]:
                lines.append(f"- {item}")
        else:
            lines.append("No new work or decisions have been recorded since our last sync.")
        task = brief["current_work"]
        if task:
            current = self.state.get("current_work") or {}
            lines.append(
                "I'm working on: %s (%s; next: %s)." % (
                    task["intent"],
                    current.get("progress") or task["status"],
                    current.get("next_step") or "not recorded",
                )
            )
        else:
            lines.append("I'm not recording work in progress.")
        if brief["open_questions"]:
            lines.append("I need from you:")
            for question in brief["open_questions"]:
                lines.append(
                    f"- {question['question_id']}: {question['question']} "
                    f"[{question['priority']}; {question['status']}]"
                )
        else:
            lines.append("I have no open questions for you.")
        if brief["pending_requests"]:
            lines.append("Requests waiting between us:")
            for request in brief["pending_requests"]:
                lines.append(
                    f"- {request['request_id']}: {request['content']} "
                    f"[{request['status']}]"
                )
        if brief["constraints"]:
            lines.append("Constraints you recorded:")
            for constraint in brief["constraints"]:
                lines.append(
                    f"- {constraint['content']} (expires {constraint.get('expires') or 'when withdrawn'})"
                )
        else:
            lines.append("No standing constraints are recorded.")
        if brief["new_reflections"]:
            lines.append("Recent reflections:")
            for reflection in brief["new_reflections"]:
                lines.append(f"- {reflection['reflection']}")
        return "\n".join(lines)

    def sync_brief(self):
        events = self._events()
        start = 0
        last_sync = self.state.get("last_sync_event_id")
        if last_sync:
            for index, event in enumerate(events):
                if event["event_id"] == last_sync:
                    start = index + 1
                    break
        since = events[start:]
        completed = [
            e for e in since
            if e["type"] == "work_status_changed"
            and e.get("data", {}).get("status") == "done"
        ]
        active = self.current_task()
        open_questions = [
            q for q in self.state["outbox"]
            if q.get("status") in (
                "open", "awaiting_todd", "deferred", "blocked_on_todd"
            )
        ]
        pending_requests = [
            row for row in self.state.get("pending_requests", [])
            if row.get("status") in (
                "waiting_for_digital_todd",
                "waiting_for_work_completion",
                "ready_for_sync",
                "queued_as_work",
            )
        ]
        active_constraints = [
            c for c in self.state["constraints"]
            if c.get("status") == "active"
        ]
        activity = []
        for event in since:
            data = event.get("data", {})
            event_type = event.get("type")
            if event_type == "work_created":
                task = data.get("task", {})
                activity.append(f"Added own work: {task.get('intent', event['subject'])}.")
            elif event_type == "todd_request_queued":
                task = data.get("task", {})
                activity.append(f"Queued a request as my work: {task.get('intent', event['subject'])}.")
            elif event_type == "work_status_changed":
                activity.append(
                    f"Updated {event['subject']} to {data.get('status', 'unknown')}"
                    + (f": {data['notes']}" if data.get("notes") else ".")
                )
            elif event_type == "reflection_written":
                reflection = data.get("reflection", {}).get("reflection", "")
                activity.append(f"Wrote a reflection: {reflection}")
            elif event_type == "suggestion_decision":
                action = "accepted" if data.get("accepted") else "declined"
                activity.append(f"Reviewed and {action} suggestion {event['subject']}.")
            elif event_type == "question_asked":
                question = data.get("question", {}).get("question", "")
                activity.append(f"Asked you: {question}")
        brief = {
            "since": events[start - 1]["ts"] if start and events else None,
            "completed": completed,
            "activity": activity,
            "current_work": active,
            "open_questions": open_questions,
            "pending_requests": pending_requests,
            "constraints": active_constraints,
            "new_reflections": self.state["reflections"][-3:],
            "recent_events": [
                {
                    "event_id": e["event_id"],
                    "ts": e["ts"],
                    "type": e["type"],
                    "actor": e["actor"],
                    "subject": e["subject"],
                    "note": e["note"],
                }
                for e in since[-12:]
            ],
        }

        def mutate(state):
            state["last_sync_event_id"] = (
                events[-1]["event_id"] if events else None
            )

        self._commit(
            "sync_completed", actor="digital_todd", subject="co_pilot_sync",
            note="A local co-pilot sync brief was produced.",
            data={"open_question_count": len(open_questions)},
            mutate=mutate,
        )
        return brief

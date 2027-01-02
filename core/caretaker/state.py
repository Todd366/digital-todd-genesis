"""Persistent, provenance-aware local focus and work state."""

import json
import os
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path

from core.paths import dt_path


WORK_STATUSES = {
    "queued", "proposed", "active", "interrupted", "paused",
    "blocked", "completed", "declined",
}


def _now():
    return datetime.now(timezone.utc).isoformat()


def _parse_time(value):
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)
        return parsed
    except ValueError:
        return None


class CaretakerState:
    def __init__(self, path=None, events_path=None):
        self.path = Path(path or dt_path("data/caretaker/state.json"))
        self.events_path = Path(
            events_path or dt_path("data/caretaker/events.jsonl")
        )
        self.read_errors = []
        self.write_blocked = False
        self.state = self._load()

    @staticmethod
    def _default():
        return {
            "schema_version": 1,
            "focus": None,
            "quiet_topics": [],
            "work_items": [],
            "runtime_id": None,
            "updated_at": None,
        }

    def _load(self):
        if not self.path.exists():
            return self._default()
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            self.read_errors.append(str(exc))
            self.write_blocked = True
            return self._default()
        if not isinstance(data, dict):
            self.read_errors.append("caretaker state root must be an object")
            self.write_blocked = True
            return self._default()
        tasks = data.get("work_items", [])
        quiet = data.get("quiet_topics", [])
        if not isinstance(tasks, list) or not isinstance(quiet, list):
            self.read_errors.append("work_items and quiet_topics must be lists")
            self.write_blocked = True
            return self._default()
        focus = data.get("focus")
        if focus is not None and (
            not isinstance(focus, dict)
            or not isinstance(focus.get("topic"), str)
        ):
            self.read_errors.append("invalid focus preference")
            self.write_blocked = True
            return self._default()
        if any(
            not isinstance(item, dict) or not isinstance(item.get("topic"), str)
            for item in quiet
        ):
            self.read_errors.append("invalid quiet-topic preference")
            self.write_blocked = True
            return self._default()
        for task in tasks:
            if (
                not isinstance(task, dict)
                or not isinstance(task.get("id"), str)
                or not isinstance(task.get("description"), str)
                or task.get("status") not in WORK_STATUSES
            ):
                self.read_errors.append("invalid work item")
                self.write_blocked = True
                return self._default()
        state = self._default()
        state.update(data)
        return state

    def _ensure_writable(self):
        if self.write_blocked:
            raise RuntimeError(
                "Caretaker state is unreadable; writes are blocked and "
                "the original file was preserved."
            )

    def _save(self):
        self._ensure_writable()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.state["updated_at"] = _now()
        fd, temporary = tempfile.mkstemp(
            dir=str(self.path.parent), prefix=".caretaker-", text=True
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                json.dump(self.state, fh, ensure_ascii=False, indent=2)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(temporary, self.path)
        except Exception:
            try:
                os.unlink(temporary)
            except OSError:
                pass
            raise

    def _event(self, event_type, **details):
        self.events_path.parent.mkdir(parents=True, exist_ok=True)
        row = {
            "event_id": str(uuid.uuid4()),
            "timestamp": _now(),
            "event_type": event_type,
            "details": details,
        }
        with self.events_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        return row

    def set_focus(self, topic, until=None, source="todd"):
        self._ensure_writable()
        topic = str(topic or "").strip()
        if not topic:
            raise ValueError("Focus topic is required.")
        if until and _parse_time(until) is None:
            raise ValueError("Focus expiry must be an ISO date or timestamp.")
        self.state["focus"] = {
            "topic": topic[:120],
            "until": until,
            "source": source,
            "updated_at": _now(),
        }
        self._event("focus_set", topic=topic[:120], until=until, source=source)
        self._save()
        return self.state["focus"]

    def mute_topic(self, topic, until=None, source="todd"):
        self._ensure_writable()
        topic = str(topic or "").strip()
        if not topic:
            raise ValueError("Quiet topic is required.")
        if until and _parse_time(until) is None:
            raise ValueError("Quiet period expiry must be an ISO date or timestamp.")
        key = topic.casefold()
        self.state["quiet_topics"] = [
            item for item in self.state["quiet_topics"]
            if item.get("topic", "").casefold() != key
        ]
        item = {
            "topic": topic[:120],
            "until": until,
            "source": source,
            "updated_at": _now(),
        }
        self.state["quiet_topics"].append(item)
        self._event("topic_muted", topic=topic[:120], until=until, source=source)
        self._save()
        return item

    def unmute_topic(self, topic, source="todd"):
        self._ensure_writable()
        key = str(topic or "").strip().casefold()
        before = len(self.state["quiet_topics"])
        self.state["quiet_topics"] = [
            item for item in self.state["quiet_topics"]
            if item.get("topic", "").casefold() != key
        ]
        removed = before - len(self.state["quiet_topics"])
        self._event("topic_unmuted", topic=topic, removed=removed, source=source)
        self._save()
        return removed

    def quiet_topics(self, now=None):
        now = now or datetime.now(timezone.utc)
        result = []
        expired = []
        for item in self.state["quiet_topics"]:
            expiry = _parse_time(item.get("until"))
            if expiry and expiry <= now:
                expired.append(item)
            else:
                result.append(item)
        if expired and not self.write_blocked:
            self.state["quiet_topics"] = result
            self._event("quiet_period_expired", topics=[i["topic"] for i in expired])
            self._save()
        return result

    def is_quiet(self, topic):
        topic = str(topic or "").casefold()
        return any(
            item["topic"].casefold() in topic
            for item in self.quiet_topics()
        )

    def add_work(self, description, source="todd", approved=True, priority=50):
        self._ensure_writable()
        description = str(description or "").strip()
        if not description:
            raise ValueError("Work description is required.")
        if not isinstance(priority, int) or isinstance(priority, bool):
            raise ValueError("Priority must be an integer.")
        item = {
            "id": str(uuid.uuid4())[:8],
            "description": description[:1000],
            "status": "queued" if approved else "proposed",
            "source": str(source)[:120],
            "priority": max(0, min(100, priority)),
            "created_at": _now(),
            "updated_at": _now(),
            "history": [],
        }
        self.state["work_items"].append(item)
        self._event(
            "work_added", work_id=item["id"], status=item["status"],
            source=item["source"], description=item["description"],
        )
        self._save()
        return item

    def _find_work(self, work_id):
        work_id = str(work_id or "").strip()
        for item in self.state["work_items"]:
            if item["id"] == work_id:
                return item
        return None

    def transition_work(self, work_id, status, reason="", source="todd"):
        self._ensure_writable()
        if status not in WORK_STATUSES:
            raise ValueError("Unknown work status: " + str(status))
        item = self._find_work(work_id)
        if item is None:
            return None
        previous = item["status"]
        item["status"] = status
        item["updated_at"] = _now()
        history = item.setdefault("history", [])
        history.append({
            "timestamp": item["updated_at"],
            "from": previous,
            "to": status,
            "reason": str(reason or "")[:500],
            "source": str(source)[:120],
        })
        self._event(
            "work_transition", work_id=item["id"], previous=previous,
            status=status, reason=str(reason or "")[:500], source=source,
        )
        self._save()
        return item

    def start_next_work(self, source="caretaker"):
        candidates = [
            item for item in self.state["work_items"]
            if item["status"] == "queued"
        ]
        if not candidates:
            return None
        candidates.sort(key=lambda item: (-item["priority"], item["created_at"]))
        return self.transition_work(
            candidates[0]["id"], "active",
            reason="Selected from approved local work queue.",
            source=source,
        )

    def resume_interrupted(self, work_id, source="todd"):
        return self.transition_work(
            work_id, "active",
            reason="Resumed after interruption by explicit request.",
            source=source,
        )

    def active_work(self):
        return [
            item for item in self.state["work_items"]
            if item["status"] in ("active", "interrupted")
        ]

    def summary(self):
        return {
            "focus": self.state.get("focus"),
            "quiet_topics": self.quiet_topics(),
            "work_items": list(self.state["work_items"]),
            "active_work": self.active_work(),
            "read_errors": list(self.read_errors),
            "status": "degraded" if self.write_blocked else "ok",
        }

    def recover_after_restart(self, runtime_id=None):
        self._ensure_writable()
        runtime_id = runtime_id or str(uuid.uuid4())
        previous_runtime = self.state.get("runtime_id")
        recovered = []
        if previous_runtime and previous_runtime != runtime_id:
            for item in self.state["work_items"]:
                if item["status"] == "active":
                    item["status"] = "interrupted"
                    item["updated_at"] = _now()
                    item.setdefault("history", []).append({
                        "timestamp": item["updated_at"],
                        "from": "active",
                        "to": "interrupted",
                        "reason": "Runtime restarted before completion.",
                        "source": "recovery",
                    })
                    recovered.append(item["id"])
            if recovered:
                self._event("work_recovered_after_restart", work_ids=recovered)
        self.state["runtime_id"] = runtime_id
        self._save()
        return recovered

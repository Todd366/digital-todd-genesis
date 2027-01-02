"""Local caretaker health cycle; it never contacts external systems."""

import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

from core.caretaker.state import CaretakerState
from core.identity.system_integrity import audit_system_integrity
from core.paths import dt_path


def _now():
    return datetime.now(timezone.utc).isoformat()


class CaretakerCycle:
    def __init__(
        self,
        state_path=None,
        events_path=None,
        cycles_path=None,
        audit=None,
    ):
        self.state_path = state_path
        self.events_path = events_path
        self.cycles_path = Path(
            cycles_path or dt_path("data/caretaker/cycles.jsonl")
        )
        self.audit = audit or audit_system_integrity
        self.runtime_id = str(uuid.uuid4())

    def _latest_cycle(self):
        if not self.cycles_path.exists():
            return None
        latest = None
        with self.cycles_path.open("rb") as fh:
            for line_number, raw in enumerate(fh, start=1):
                try:
                    row = json.loads(raw.decode("utf-8"))
                    if not isinstance(row, dict) or not isinstance(row.get("status"), str):
                        raise ValueError("cycle record must include a status")
                    latest = row
                except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
                    raise RuntimeError(
                        f"Caretaker cycle history is unreadable at line {line_number}; "
                        "new checkpoints were not written."
                    ) from exc
        return latest

    def _append_cycle(self, row):
        self.cycles_path.parent.mkdir(parents=True, exist_ok=True)
        with self.cycles_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            fh.flush()
            os.fsync(fh.fileno())

    def run_once(self):
        previous = self._latest_cycle()
        integrity = self.audit()
        if not isinstance(integrity, dict) or not isinstance(
            integrity.get("status"), str
        ):
            raise RuntimeError("Integrity audit returned an invalid status record.")

        state = CaretakerState(self.state_path, self.events_path)
        state_error = (
            "persistent caretaker state unavailable"
            if state.write_blocked else None
        )

        work_counts = None
        if state_error is None:
            work_counts = {}
            for item in state.state["work_items"]:
                status = item["status"]
                work_counts[status] = work_counts.get(status, 0) + 1

        life_result = None
        try:
            from core.life.store import LifeStore
            life_result = LifeStore().process_cycle()
        except (OSError, RuntimeError, ValueError) as exc:
            state_error = state_error or f"life state unavailable: {exc}"

        degraded = integrity["status"] != "operational" or state_error is not None
        status = "degraded" if degraded else "operational"
        previous_status = previous.get("status") if previous else None
        row = {
            "cycle_id": str(uuid.uuid4()),
            "timestamp": _now(),
            "runtime_id": self.runtime_id,
            "status": status,
            "status_changed": (
                previous_status is not None and previous_status != status
            ),
            "integrity_status": integrity["status"],
            "integrity_errors": integrity.get("integrity_errors"),
            "work_counts": work_counts,
            "state_error": state_error,
            "life_cycle": life_result,
        }
        self._append_cycle(row)
        if status == "degraded" and previous_status != "degraded":
            print(
                "Caretaker cycle: local state or integrity is degraded; "
                "see the latest caretaker cycle record.",
                flush=True,
            )
        elif row["status_changed"]:
            print(
                f"Caretaker cycle: local status changed to {status}.",
                flush=True,
            )
        return row

    def run_forever(self, interval_seconds=3600, stop_event=None):
        if (
            not isinstance(interval_seconds, int)
            or isinstance(interval_seconds, bool)
            or not 60 <= interval_seconds <= 86400
        ):
            raise ValueError("Cycle interval must be between 60 and 86400 seconds.")
        if stop_event is None:
            import threading
            stop_event = threading.Event()
        try:
            while not stop_event.is_set():
                self.run_once()
                if stop_event.wait(interval_seconds):
                    break
        finally:
            from core.life.store import LifeStore
            LifeStore().checkpoint_clean_exit()

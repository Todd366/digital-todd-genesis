import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path

from core.paths import dt_path


class IdentityGrowth:
    def __init__(self, path=None):
        self.path = Path(path or dt_path("data/identity/growth.jsonl"))
        self.read_errors = []

    def _load(self):
        self.read_errors = []
        records = []
        if not self.path.exists():
            return records
        try:
            with self.path.open("rb") as fh:
                for line_number, raw in enumerate(fh, start=1):
                    try:
                        record = json.loads(raw.decode("utf-8").strip())
                        if not isinstance(record, dict):
                            raise ValueError("record must be a JSON object")
                        records.append(record)
                    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
                        self.read_errors.append({
                            "line": line_number,
                            "error": str(exc),
                        })
        except OSError as exc:
            self.read_errors.append({"line": None, "error": str(exc)})
        return records

    def record(self, source_counts=None):
        source_counts = source_counts or {}
        records = self._load()
        previous = records[-1] if records else None
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "record_type": "IDENTITY_GROWTH",
            "source_counts": {
                str(key)[:80]: int(value)
                for key, value in source_counts.items()
                if isinstance(value, (int, float)) and not isinstance(value, bool)
            },
            "previous_hash": previous.get("hash") if previous else "GENESIS",
        }
        record["hash"] = hashlib.sha256(
            json.dumps(record, sort_keys=True, ensure_ascii=False).encode("utf-8")
        ).hexdigest()
        if self.read_errors:
            raise RuntimeError(
                "Growth writes are blocked because existing records "
                "could not be read safely."
            )
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, temp_path = tempfile.mkstemp(
            dir=str(self.path.parent),
            prefix=".growth.",
            text=True,
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                if self.path.exists():
                    with self.path.open("rb") as original:
                        fh.write(original.read().decode("utf-8"))
                fh.write(json.dumps(record, ensure_ascii=False) + "\n")
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(temp_path, self.path)
        except Exception:
            try:
                os.unlink(temp_path)
            except OSError:
                pass
            raise
        return record

    def latest(self):
        records = self._load()
        return records[-1] if records else None

    def verify_chain(self):
        records = self._load()
        if self.read_errors:
            return False, len(records), "invalid growth records"
        previous = "GENESIS"
        for index, record in enumerate(records, start=1):
            if record.get("previous_hash") != previous:
                return False, len(records), f"previous-hash break at entry {index}"
            body = dict(record)
            recorded_hash = body.pop("hash", None)
            expected = hashlib.sha256(
                json.dumps(body, sort_keys=True, ensure_ascii=False).encode("utf-8")
            ).hexdigest()
            if recorded_hash != expected:
                return False, len(records), f"hash break at entry {index}"
            previous = recorded_hash
        return True, len(records), "ok"

"""Todd-only, explicit, local profiles for other people."""

import json
import os
import re
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path

from core.paths import dt_path


def _now():
    return datetime.now(timezone.utc).isoformat()


class PeopleProfileStore:
    def __init__(self, path=None):
        self.path = Path(path or dt_path("data/people_profiles/profiles.jsonl"))
        self.read_errors = []

    def _read(self):
        self.read_errors = []
        records = []
        if not self.path.exists():
            return records
        try:
            with self.path.open("rb") as fh:
                for line_number, raw in enumerate(fh, start=1):
                    try:
                        row = json.loads(raw.decode("utf-8").strip())
                        if not isinstance(row, dict):
                            raise ValueError("profile record must be an object")
                        if not isinstance(row.get("profile_id"), str):
                            raise ValueError("profile record requires profile_id")
                        records.append(row)
                    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
                        self.read_errors.append({"line": line_number, "error": str(exc)})
        except OSError as exc:
            self.read_errors.append({"line": None, "error": str(exc)})
        return records

    def _append(self, record):
        if self.read_errors:
            raise RuntimeError(
                "People-profile writes are blocked because the existing "
                "profile store could not be read safely."
            )
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fd, temp_path = tempfile.mkstemp(
            dir=str(self.path.parent), prefix=".people-", text=True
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

    def record(self, name, fact, source="todd"):
        name = re.sub(r"\s+", " ", str(name or "").strip())[:80]
        fact = re.sub(r"\s+", " ", str(fact or "").strip())[:2000]
        if not name or not fact:
            raise ValueError("Both the person's name and the recorded fact are required.")
        records = self._read()
        if self.read_errors:
            raise RuntimeError("People-profile writes are blocked; original data was preserved.")
        record = {
            "profile_id": str(uuid.uuid4()),
            "name": name,
            "fact": fact,
            "source": str(source)[:120],
            "recorded_at": _now(),
            "deleted": False,
        }
        self._append(record)
        return record

    def _find_name(self, name):
        key = str(name or "").strip().casefold()
        return [
            row for row in self._read()
            if not row.get("deleted")
            and str(row.get("name", "")).strip().casefold() == key
        ]

    def get(self, name):
        records = self._read()
        if self.read_errors:
            return records, "People-profile data could not be read safely."
        found = self._find_name(name)
        if not found:
            return [], None
        return found, None

    def delete_person(self, name, source="todd"):
        key = str(name or "").strip().casefold()
        if not key:
            raise ValueError("A person name is required.")
        records = self._read()
        if self.read_errors:
            raise RuntimeError("People-profile writes are blocked; original data was preserved.")
        matched = [
            row for row in records
            if not row.get("deleted")
            and str(row.get("name", "")).strip().casefold() == key
        ]
        for row in matched:
            row["deleted"] = True
            row["deleted_at"] = _now()
            row["deleted_source"] = str(source)[:120]
        if matched:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            fd, temp_path = tempfile.mkstemp(
                dir=str(self.path.parent), prefix=".people-", text=True
            )
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as fh:
                    for row in records:
                        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
                    fh.flush()
                    os.fsync(fh.fileno())
                os.replace(temp_path, self.path)
            except Exception:
                try:
                    os.unlink(temp_path)
                except OSError:
                    pass
                raise
        return len(matched)

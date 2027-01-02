"""
core/conversation/thread_memory.py -- verbatim conversation memory (roadmap B25).

The old in-memory turn list kept 6 turns, cut user text to 120 chars and the assistant's
reply to 150 chars, and the model prompt trimmed all of it away (the user block had a
156-character budget). ThreadMemory keeps EVERY turn of the session, verbatim, in memory
and in an append-only JSONL file (data/conversations/<session>.jsonl), so that questions
about the conversation itself are answered from the record, never from a model's guess.
"""
import glob
import json
import os
import time
import re

from core.paths import dt_path


class ThreadMemory:
    def __init__(self, session_id=None, directory=None, persist=True):
        self.session_id = session_id or "%s_%d" % (
            time.strftime("%Y%m%d_%H%M%S"), os.getpid())
        self.directory = directory or dt_path("data/conversations")
        self.persist = persist
        self.turns = []
        self.read_errors = []
        self.write_errors = []

    @property
    def path(self):
        return os.path.join(self.directory, self.session_id + ".jsonl")

    def add(self, user, assistant, route="", is_todd=None, notes=None):
        row = {
            "seq": len(self.turns) + 1,
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
            "user": str(user or ""),
            "assistant": str(assistant or ""),
            "route": route or "",
        }
        if is_todd is not None:
            row["is_todd"] = bool(is_todd)
        if notes:
            row["notes"] = [str(n) for n in notes][:8]
        self.turns.append(row)
        if self.persist:
            try:
                os.makedirs(self.directory, exist_ok=True)
                with open(self.path, "a", encoding="utf-8") as fh:
                    fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            except OSError as exc:
                self.write_errors.append(str(exc))
        return row

    def substantive(self):
        """Turns that are not themselves recall answers."""
        return [t for t in self.turns if t.get("route") != "recall"]

    def number_of(self, turn):
        """1-based position of a turn among the substantive turns."""
        for i, t in enumerate(self.substantive(), 1):
            if t is turn:
                return i
        return 0

    def last(self):
        s = self.substantive()
        return s[-1] if s else None

    def find(self, terms, limit=3):
        terms = [t.lower() for t in terms if t]
        hits = []
        if not terms:
            return hits
        for t in self.substantive():
            hay = (t["user"] + " " + t["assistant"]).lower()
            if all(term in hay for term in terms):
                hits.append(t)
        return hits[-limit:]

    def previous_session_turns(self, limit=6):
        """Last turns of the most recent earlier session on disk (or [], date)."""
        self.read_errors = []
        try:
            files = sorted(glob.glob(os.path.join(self.directory, "*.jsonl")))
            files = [
                path for path in files
                if os.path.basename(path) != self.session_id + ".jsonl"
            ]
            for path in reversed(files):
                rows = []
                with open(path, "rb") as file:
                    for line_number, raw_line in enumerate(file, start=1):
                        try:
                            line = raw_line.decode("utf-8").strip()
                        except UnicodeDecodeError as exc:
                            self.read_errors.append({
                                "file": os.path.basename(path),
                                "line": line_number,
                                "error": f"invalid UTF-8: {exc}",
                            })
                            continue

                        if not line:
                            continue
                        try:
                            row = json.loads(line)
                            if not isinstance(row, dict):
                                raise ValueError("record must be a JSON object")
                            rows.append(row)
                        except (json.JSONDecodeError, ValueError) as exc:
                            self.read_errors.append({
                                "file": os.path.basename(path),
                                "line": line_number,
                                "error": str(exc),
                            })

                rows = [
                    row for row in rows
                    if row.get("route") != "recall"
                    and row.get("is_todd") is not False
                ]
                if rows:
                    return rows[-limit:], os.path.basename(path)[:-6]
        except OSError as exc:
            self.read_errors.append({
                "file": None,
                "line": None,
                "error": str(exc),
            })
        return [], None

    @staticmethod
    def normalize_name(name):
        text = re.sub(r"[^a-z0-9_-]+", "-", str(name or "").lower()).strip("-")
        text = re.sub(r"-+", "-", text)[:48]
        return text

    def load(self):
        """Load an existing session into memory, preserving valid JSONL rows."""
        self.turns = []
        self.read_errors = []
        if not os.path.isfile(self.path):
            return self
        try:
            with open(self.path, "rb") as fh:
                for line_number, raw in enumerate(fh, start=1):
                    try:
                        row = json.loads(raw.decode("utf-8").strip())
                        if not isinstance(row, dict):
                            raise ValueError("record must be a JSON object")
                        self.turns.append(row)
                    except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
                        self.read_errors.append({
                            "file": os.path.basename(self.path),
                            "line": line_number,
                            "error": str(exc),
                        })
        except OSError as exc:
            self.read_errors.append({
                "file": os.path.basename(self.path),
                "line": None,
                "error": str(exc),
            })
        return self

    @classmethod
    def list_sessions(cls, directory=None, limit=20):
        directory = directory or dt_path("data/conversations")
        sessions = []
        try:
            paths = glob.glob(os.path.join(directory, "*.jsonl"))
        except OSError:
            paths = []
        for path in sorted(paths, key=os.path.getmtime, reverse=True)[:limit]:
            session_id = os.path.basename(path)[:-6]
            last_turn = None
            try:
                with open(path, "rb") as fh:
                    lines = fh.readlines()[-20:]
                for raw in reversed(lines):
                    try:
                        row = json.loads(raw.decode("utf-8").strip())
                        if isinstance(row, dict):
                            last_turn = row
                            break
                    except (UnicodeDecodeError, json.JSONDecodeError):
                        continue
            except OSError:
                continue
            sessions.append({
                "id": session_id,
                "updated_at": last_turn.get("ts") if last_turn else None,
                "turn_count": cls._count_rows(path),
            })
        return sessions

    @staticmethod
    def _count_rows(path):
        count = 0
        try:
            with open(path, "rb") as fh:
                for raw in fh:
                    try:
                        row = json.loads(raw.decode("utf-8").strip())
                        if isinstance(row, dict):
                            count += 1
                    except (UnicodeDecodeError, json.JSONDecodeError):
                        continue
        except OSError:
            return 0
        return count

    def search_other_sessions(self, terms, limit=5, max_sessions=20):
        """Search other persisted threads for Todd-authorized cross-thread recall."""
        terms = [
            str(term).lower() for term in (terms or [])
            if str(term).strip()
        ]
        if not terms:
            return []
        hits = []
        try:
            paths = sorted(
                glob.glob(os.path.join(self.directory, "*.jsonl")),
                key=os.path.getmtime,
                reverse=True,
            )
        except OSError:
            return hits
        for path in paths[:max_sessions]:
            session_id = os.path.basename(path)[:-6]
            if session_id == self.session_id:
                continue
            try:
                with open(path, "rb") as fh:
                    for raw in fh:
                        try:
                            row = json.loads(raw.decode("utf-8").strip())
                        except (UnicodeDecodeError, json.JSONDecodeError):
                            continue
                        if not isinstance(row, dict):
                            continue
                        hay = (
                            str(row.get("user", ""))
                            + " "
                            + str(row.get("assistant", ""))
                        ).lower()
                        if all(term in hay for term in terms):
                            hits.append({
                                "session_id": session_id,
                                "user": str(row.get("user", "")),
                                "assistant": str(row.get("assistant", "")),
                                "ts": row.get("ts"),
                            })
                            if len(hits) >= limit:
                                return hits
            except OSError:
                continue
        return hits


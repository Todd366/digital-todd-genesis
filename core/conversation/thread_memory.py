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

from core.paths import dt_path


class ThreadMemory:
    def __init__(self, session_id=None, directory=None, persist=True):
        self.session_id = session_id or "%s_%d" % (
            time.strftime("%Y%m%d_%H%M%S"), os.getpid())
        self.directory = directory or dt_path("data/conversations")
        self.persist = persist
        self.turns = []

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
            except Exception:
                pass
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
        try:
            files = sorted(glob.glob(os.path.join(self.directory, "*.jsonl")))
            files = [f for f in files if os.path.basename(f) != self.session_id + ".jsonl"]
            for f in reversed(files):
                rows = []
                with open(f, encoding="utf-8") as fh:
                    for line in fh:
                        try:
                            rows.append(json.loads(line))
                        except Exception:
                            continue
                rows = [r for r in rows
                        if r.get("route") != "recall"
                        and r.get("is_todd") is not False]
                if rows:
                    return rows[-limit:], os.path.basename(f)[:-6]
        except Exception:
            pass
        return [], None

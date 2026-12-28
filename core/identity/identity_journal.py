"""
core/identity/identity_journal.py

Append-only, hash-chained journal of Digital Todd's own growth with
Todd: sessions, decisions, lessons, milestones, corrections, facts.

- Stored at data/identity/journal.jsonl (override: DIGITAL_TODD_JOURNAL).
  Git-ignored: it holds Todd's private decisions.
- Each entry carries the previous entry's hash, so edits or deletions
  in the middle are detectable via verify_chain().
- prompt_line() feeds a compact summary into Todd-only prompts, so the
  identity visibly accumulates across sessions.
- Only call record() for verified-Todd speakers (callers enforce this).
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from typing import List, Optional, Tuple

KINDS = {
    "session", "milestone", "decision", "lesson",
    "correction", "preference", "fact",
}
MAX_TEXT = 2000

_BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)


def _default_path() -> str:
    return os.environ.get("DIGITAL_TODD_JOURNAL") or os.path.join(
        _BASE_DIR, "data", "identity", "journal.jsonl"
    )


def _digest(entry: dict) -> str:
    body = {k: entry[k] for k in
            ("seq", "ts", "kind", "text", "source", "prev")}
    raw = json.dumps(body, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class IdentityJournal:
    def __init__(self, path: Optional[str] = None):
        self.path = path or _default_path()
        self.read_errors = []

    def _read(self) -> List[dict]:
        self.read_errors = []
        entries: List[dict] = []
        try:
            with open(self.path, "rb") as fh:
                for line_number, raw_line in enumerate(fh, start=1):
                    try:
                        line = raw_line.decode("utf-8").strip()
                    except UnicodeDecodeError as exc:
                        self.read_errors.append({
                            "line": line_number,
                            "error": f"invalid UTF-8: {exc}",
                        })
                        continue

                    if not line:
                        continue
                    try:
                        entry = json.loads(line)
                        if not isinstance(entry, dict):
                            raise ValueError("record must be a JSON object")
                        required = {"seq", "ts", "kind", "text", "source", "prev", "hash"}
                        if not required.issubset(entry):
                            raise ValueError("record is missing required journal fields")
                        if not isinstance(entry["seq"], int) or isinstance(entry["seq"], bool):
                            raise ValueError("journal sequence must be an integer")
                        if any(
                            not isinstance(entry[field], str)
                            for field in ("ts", "kind", "text", "source", "prev", "hash")
                        ):
                            raise ValueError("journal text fields must be strings")
                        entries.append(entry)
                    except (ValueError, TypeError) as exc:
                        self.read_errors.append({
                            "line": line_number,
                            "error": str(exc),
                        })
        except FileNotFoundError:
            pass
        except OSError as exc:
            self.read_errors.append({
                "line": None,
                "error": str(exc),
            })
        return entries

    def record(self, kind: str, text: str, source: str = "todd") -> dict:
        if kind not in KINDS:
            raise ValueError(f"Unknown journal kind: {kind}")
        text = (text or "").strip()[:MAX_TEXT]
        if not text:
            raise ValueError("Empty journal text.")
        entries = self._read()
        if self.read_errors:
            raise RuntimeError(
                "Identity journal writes are blocked because existing records "
                "could not be read safely. Original data was preserved."
            )

        valid, _, reason = self.verify_chain()
        if not valid:
            raise RuntimeError(
                "Identity journal writes are blocked because the existing "
                f"hash chain is invalid ({reason}). Original data was preserved."
            )

        last = entries[-1] if entries else None
        entry = {
            "seq": (last["seq"] + 1) if last else 1,
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "kind": kind,
            "text": text,
            "source": source,
            "prev": last["hash"] if last else "GENESIS",
        }
        entry["hash"] = _digest(entry)
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return entry

    def verify_chain(self) -> Tuple[bool, int, str]:
        entries = self._read()
        if self.read_errors:
            return False, len(entries), (
                f"invalid journal records: {len(self.read_errors)}"
            )
        prev = "GENESIS"
        for i, e in enumerate(entries, start=1):
            try:
                if e["prev"] != prev or e["seq"] != i \
                        or _digest(e) != e["hash"]:
                    return False, len(entries), f"break at entry {i}"
            except KeyError:
                return False, len(entries), f"malformed entry {i}"
            prev = e["hash"]
        return True, len(entries), "ok"

    def stats(self) -> dict:
        entries = self._read()
        chain_valid, _, chain_status = self.verify_chain()
        return {
            "entries": len(entries),
            "sessions": sum(1 for e in entries if e.get("kind") == "session"),
            "first_ts": entries[0]["ts"] if entries else None,
            "read_errors": list(self.read_errors),
            "chain_valid": chain_valid,
            "chain_status": chain_status,
        }

    def prompt_line(self, n: int = 2, max_chars: int = 260) -> str:
        entries = self._read()
        if not entries:
            if self.read_errors:
                return (
                    "IDENTITY JOURNAL INTEGRITY WARNING: "
                    "records could not be read safely; writes are blocked."
                )[:max_chars]
            return ""
        s = self.stats()
        notable = [e for e in entries if e.get("kind") != "session"][-n:]
        head = (
            f"IDENTITY JOURNAL (your own growth with Todd): "
            f"{s['sessions']} sessions and {s['entries']} entries since "
            f"{s['first_ts'][:10]}."
        )
        if not s["chain_valid"]:
            head += (
                " INTEGRITY WARNING: the journal hash chain is invalid; "
                "new writes are blocked pending repair."
            )
        if not notable:
            return head
        lines = [
            f"- [{e['kind']}] {e['text'][:70]}" for e in notable
        ]
        out = head + " Most recent: " + " ".join(lines)
        return out[:max_chars]


def record_session(is_todd: bool, verified: bool, source: str) -> None:
    """Log a Todd session opening. Never raises; failures go to stderr."""
    if not is_todd:
        return
    try:
        IdentityJournal().record(
            "session",
            "verified Todd session" if verified
            else "UNVERIFIED Todd session",
            source=source,
        )
    except Exception as exc:  # journal must never break a session
        print(f"[journal] session write failed: {exc}", file=sys.stderr)

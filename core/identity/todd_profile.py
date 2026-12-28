"""
core/identity/todd_profile.py

Digital Todd's persistent picture of Todd, and of its own
growth.

This does NOT duplicate the cognitive ledger -- the ledger
already persists every conversation subject/content forever
(data/cognitive_ledger/runtime_ledger.jsonl). This module reads
that to surface recent focus areas, and adds two things the
ledger doesn't track on its own:

- ideas.jsonl: things Todd explicitly raises as ideas/plans,
  logged separately from ordinary conversation so they're easy
  to pull back up later.
- self_created_skills.jsonl: capabilities Digital Todd itself
  gains over time (new modules, fixed pipelines, new behaviors).
  This is a log, not an autonomous skill-creation engine -- that
  would be a [FUTURE STATE] capability. Today it's written to
  whenever a real capability is added to the codebase, so the
  history is honest and inspectable.

Everything here is plain JSONL, same pattern as the rest of the
system (ledger, states, corrections), so it's trivial to read,
back up, or migrate later.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Dict
from core.paths import dt_path

LEDGER_PATH = Path(dt_path("data/cognitive_ledger/runtime_ledger.jsonl"))
IDEAS_PATH = Path(dt_path("data/todd_profile/ideas.jsonl"))
SKILLS_PATH = Path(dt_path("data/todd_profile/self_created_skills.jsonl"))

_STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were", "be", "been",
    "to", "of", "in", "on", "for", "and", "or", "but", "with",
    "it", "this", "that", "i", "you", "we", "they", "my", "your",
    "do", "does", "did", "can", "could", "will", "would", "should",
    "what", "when", "where", "why", "how", "who", "not", "no",
    "so", "if", "as", "at", "by", "me", "us", "digital", "todd",
    "buddy", "about", "explain", "want", "tell", "know", "think",
    "doing", "going", "need", "like", "just", "really", "much",
    "also", "more", "some", "any", "let", "lets", "yeah", "yep",
    "okay", "ok", "hey", "hi", "hello", "please", "thanks",
    "thank", "get", "got", "make", "made", "see", "look", "right",
    "now", "here", "there", "up", "out", "well", "good", "yes",
    "u", "am", "im", "sup", "doin",
}


def _append_jsonl(path: Path, record: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def _read_jsonl(path: Path, read_errors=None) -> List[dict]:
    key = str(path)
    if read_errors is not None:
        read_errors[key] = []

    if not path.exists():
        return []

    records = []
    with open(path, "rb") as file:
        for line_number, raw_line in enumerate(file, start=1):
            try:
                line = raw_line.decode("utf-8").strip()
            except UnicodeDecodeError as exc:
                if read_errors is not None:
                    read_errors[key].append({
                        "line": line_number,
                        "error": f"invalid UTF-8: {exc}",
                    })
                continue

            if not line:
                continue
            try:
                record = json.loads(line)
                if not isinstance(record, dict):
                    raise ValueError("record must be a JSON object")
                records.append(record)
            except (json.JSONDecodeError, ValueError) as exc:
                if read_errors is not None:
                    read_errors[key].append({
                        "line": line_number,
                        "error": str(exc),
                    })

    return records



class ToddProfile:

    def __init__(self):
        self.read_errors = {}

    def record_idea(self, text: str, tag: str = None):
        _append_jsonl(IDEAS_PATH, {
            "content": text,
            "tag": tag,
            "recorded_at": datetime.now(timezone.utc).isoformat(),
        })

    def record_self_created_skill(self, name: str, description: str):
        _append_jsonl(SKILLS_PATH, {
            "name": name,
            "description": description,
            "created_at": datetime.now(timezone.utc).isoformat(),
        })

    def recent_ideas(self, limit: int = 5) -> List[dict]:
        return _read_jsonl(IDEAS_PATH, self.read_errors)[-limit:]

    def self_created_skills(self) -> List[dict]:
        records = _read_jsonl(SKILLS_PATH, self.read_errors)

        seen = set()
        deduped = []

        for record in records:
            name = record.get("name")
            if name in seen:
                continue
            seen.add(name)
            deduped.append(record)

        return deduped

    def _ledger_subjects(self) -> List[str]:
        entries = _read_jsonl(LEDGER_PATH, self.read_errors)
        return [
            e.get("subject", "") for e in entries
            if e.get("subject")
        ]

    def top_topics(self, top_n: int = 5) -> List[str]:
        """
        Simple frequency count over ledger subjects + recorded
        ideas. No ML, no embeddings -- just what comes up most.
        Recency isn't weighted yet; this is a first pass.
        """
        words = []

        for subject in self._ledger_subjects():
            words += re.findall(r"[a-zA-Z]{3,}", subject.lower())

        for idea in _read_jsonl(IDEAS_PATH):
            words += re.findall(
                r"[a-zA-Z]{3,}", idea.get("content", "").lower()
            )

        words = [w for w in words if w not in _STOPWORDS]

        counts = Counter(words)

        return [word for word, _ in counts.most_common(top_n)]

    def as_prompt_line(self) -> str:
        """
        Short, honest summary for injection into the system
        prompt. Says what it actually has evidence for -- no
        invented psychological claims about Todd.
        """
        topics = self.top_topics(top_n=5)
        skills = self.self_created_skills()
        ideas = self.recent_ideas(limit=3)

        lines = []

        if topics:
            lines.append(
                "Recent recurring topics in conversation with "
                "Todd: " + ", ".join(topics) + "."
            )

        if ideas:
            idea_text = "; ".join(
                i.get("content", "")[:80] for i in ideas
            )
            lines.append(
                "Recent ideas Todd has raised: " + idea_text
            )

        if skills:
            lines.append(
                f"You have gained {len(skills)} logged "
                "capabilities over time. The most recent: "
                f"{skills[-1].get('name', 'unnamed')}."
            )

        if not lines:
            return (
                "No conversation history recorded yet for Todd "
                "in this profile."
            )

        lines.append(
            "Use this as context, not certainty -- these are "
            "recurring topics, not confirmed facts about what "
            "Todd is currently thinking. If asked to predict "
            "what Todd is interested in, say so explicitly as "
            "an inference from recent topics, not a known fact."
        )

        return " ".join(lines)

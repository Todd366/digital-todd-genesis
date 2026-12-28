"""
Digital Todd Persistent Memory Engine

Stores:
- episodic memory (append-only JSONL)
- semantic knowledge
- cognitive traces (append-only JSONL)

JSONL is used for append-friendly persistence.
"""

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List
from core.paths import dt_path


class PersistentMemory:

    def __init__(
        self,
        base_path: str = dt_path("data/memory")
    ):
        self.base_path = Path(base_path)
        self.base_path.mkdir(parents=True, exist_ok=True)

        self.episodic_file = self.base_path / "episodic_memory.jsonl"
        self.semantic_file = self.base_path / "semantic_memory.json"
        self.trace_file = self.base_path / "cognitive_traces.jsonl"

        self.read_errors = {}
        self.semantic_load_errors = []
        self.semantic_write_blocked = False
        self.semantic = self._load_semantic()

    def _timestamp(self):
        return datetime.now(timezone.utc).isoformat()

    def _append_jsonl(self, path: Path, record: Dict[str, Any]):
        with path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")

    def _read_jsonl(self, path: Path) -> List[Dict[str, Any]]:
        key = str(path)
        self.read_errors[key] = []

        if not path.exists():
            return []

        records = []
        # Decode each JSONL record independently. A damaged byte sequence
        # should be reported without hiding valid records after it.
        with path.open("rb") as file:
            for line_number, raw_line in enumerate(file, start=1):
                try:
                    line = raw_line.decode("utf-8").strip()
                except UnicodeDecodeError as exc:
                    self.read_errors[key].append({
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
                    self.read_errors[key].append({
                        "line": line_number,
                        "error": str(exc),
                    })

        return records

    def _load_semantic(self):
        if not self.semantic_file.exists():
            return {"concepts": {}, "relationships": []}

        try:
            with self.semantic_file.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except (json.JSONDecodeError, OSError, UnicodeDecodeError) as exc:
            self.semantic_load_errors.append(str(exc))
            self.semantic_write_blocked = True
            return {"concepts": {}, "relationships": []}

        if not isinstance(data, dict):
            self.semantic_load_errors.append(
                "Semantic memory root must be a JSON object"
            )
            self.semantic_write_blocked = True
            return {"concepts": {}, "relationships": []}

        concepts = data.get("concepts", {})
        relationships = data.get("relationships", [])
        if not isinstance(concepts, dict):
            self.semantic_load_errors.append("'concepts' must be an object")
            self.semantic_write_blocked = True
        if not isinstance(relationships, list):
            self.semantic_load_errors.append("'relationships' must be a list")
            self.semantic_write_blocked = True
        elif any(
            not isinstance(item, dict)
            or not {"subject", "relation", "object"}.issubset(item)
            for item in relationships
        ):
            self.semantic_load_errors.append(
                "Every semantic relationship must contain subject, relation, and object"
            )
            self.semantic_write_blocked = True

        if self.semantic_write_blocked:
            return {"concepts": {}, "relationships": []}

        # Keep unknown top-level fields for forward compatibility.
        normalized = dict(data)
        normalized.setdefault("concepts", {})
        normalized.setdefault("relationships", [])
        return normalized

    def _ensure_semantic_writable(self):
        if self.semantic_write_blocked:
            raise RuntimeError(
                "Semantic memory writes are blocked because the existing "
                "file could not be loaded safely. Original data was preserved."
            )

    def _save_semantic(self):
        self._ensure_semantic_writable()
        temporary = self.semantic_file.with_suffix(self.semantic_file.suffix + ".tmp")
        try:
            with temporary.open("w", encoding="utf-8") as file:
                json.dump(
                    self.semantic,
                    file,
                    indent=2,
                    ensure_ascii=False
                )
                file.flush()
            temporary.replace(self.semantic_file)
        finally:
            if temporary.exists():
                temporary.unlink()

    def save_episode(
        self,
        content: str,
        interpretation: Dict[str, Any],
        response: str,
        confidence: float,
        uncertainty: float
    ):
        record = {
            "timestamp": self._timestamp(),
            "content": content,
            "interpretation": interpretation,
            "response": response,
            "confidence": confidence,
            "uncertainty": uncertainty
        }
        self._append_jsonl(self.episodic_file, record)
        return record

    def load_episodes(self):
        return self._read_jsonl(self.episodic_file)

    def search_episodes(self, query: str):
        stop_words = {
            "what", "do", "you", "remember", "know", "about",
            "tell", "me", "the", "and", "for", "with", "that",
            "this", "have", "been", "from", "can",
        }
        query_tokens = set(
            re.findall(r"\b[a-zA-Z0-9]+\b", query.lower())
        ) - stop_words
        if not query_tokens:
            return []

        results = []
        for episode in self.load_episodes():
            searchable_parts = [
                str(episode.get("content", "")),
                str(episode.get("response", "")),
                str(episode.get("interpretation", "")),
                str(episode.get("context", "")),
            ]
            searchable_text = " ".join(searchable_parts).lower()
            content_tokens = set(
                re.findall(r"\b[a-zA-Z0-9]+\b", searchable_text)
            )
            overlap = query_tokens & content_tokens
            if overlap:
                result = dict(episode)
                result["retrieval_score"] = round(
                    len(overlap) / len(query_tokens), 3
                )
                results.append(result)

        results.sort(
            key=lambda item: item.get("retrieval_score", 0),
            reverse=True
        )
        return results

    def add_concept(
        self,
        name: str,
        concept_type: str = "unknown",
        source: str = "internal"
    ):
        self._ensure_semantic_writable()
        key = name.lower().strip()
        if not key:
            return None

        existing = self.semantic["concepts"].get(key)
        if existing:
            existing["observations"] += 1
            existing["last_seen"] = self._timestamp()
        else:
            self.semantic["concepts"][key] = {
                "name": name,
                "type": concept_type,
                "observations": 1,
                "confidence": 0.5,
                "source": source,
                "first_seen": self._timestamp(),
                "last_seen": self._timestamp()
            }

        self._save_semantic()
        return self.semantic["concepts"][key]

    def add_relationship(
        self,
        subject: str,
        relation: str,
        object_: str,
        confidence: float = 0.5,
        source: str = "internal"
    ):
        self._ensure_semantic_writable()
        relationship = {
            "subject": subject,
            "relation": relation,
            "object": object_,
            "confidence": confidence,
            "source": source,
            "timestamp": self._timestamp()
        }

        if relationship not in self.semantic["relationships"]:
            self.semantic["relationships"].append(relationship)
            self._save_semantic()

        return relationship

    def save_trace(self, trace: Dict[str, Any]):
        self._append_jsonl(self.trace_file, trace)

    def get_statistics(self):
        episodes = self.load_episodes()
        traces = self._read_jsonl(self.trace_file)
        return {
            "episodes": len(episodes),
            "concepts": len(self.semantic["concepts"]),
            "relationships": len(self.semantic["relationships"]),
            "traces": len(traces),
            "read_errors": {
                key: list(errors)
                for key, errors in self.read_errors.items()
                if errors
            },
            "semantic_load_errors": list(self.semantic_load_errors),
            "semantic_write_blocked": self.semantic_write_blocked,
        }

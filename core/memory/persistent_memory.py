"""
Digital Todd Persistent Memory Engine

Stores:
- episodic experiences
- semantic knowledge
- cognitive traces

JSONL is used for append-friendly persistence.
"""

import json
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

        self.base_path.mkdir(
            parents=True,
            exist_ok=True
        )

        self.episodic_file = (
            self.base_path
            / "episodic_memory.jsonl"
        )

        self.semantic_file = (
            self.base_path
            / "semantic_memory.json"
        )

        self.trace_file = (
            self.base_path
            / "cognitive_traces.jsonl"
        )

        self.semantic = (
            self._load_semantic()
        )

    def _timestamp(self):

        return datetime.now(
            timezone.utc
        ).isoformat()

    def _append_jsonl(
        self,
        path: Path,
        record: Dict[str, Any]
    ):

        with path.open(
            "a",
            encoding="utf-8"
        ) as file:

            file.write(
                json.dumps(
                    record,
                    ensure_ascii=False
                )
                + "\n"
            )

    def _read_jsonl(
        self,
        path: Path
    ) -> List[Dict[str, Any]]:

        if not path.exists():

            return []

        records = []

        with path.open(
            "r",
            encoding="utf-8"
        ) as file:

            for line in file:

                line = line.strip()

                if not line:
                    continue

                try:

                    records.append(
                        json.loads(line)
                    )

                except json.JSONDecodeError:

                    continue

        return records

    def _load_semantic(self):

        if not self.semantic_file.exists():

            return {
                "concepts": {},
                "relationships": []
            }

        try:

            with self.semantic_file.open(
                "r",
                encoding="utf-8"
            ) as file:

                return json.load(file)

        except (
            json.JSONDecodeError,
            OSError
        ):

            return {
                "concepts": {},
                "relationships": []
            }

    def _save_semantic(self):

        temporary = (
            self.semantic_file.with_suffix(
                ".tmp"
            )
        )

        with temporary.open(
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                self.semantic,
                file,
                indent=2,
                ensure_ascii=False
            )

        temporary.replace(
            self.semantic_file
        )

    def save_episode(
        self,
        content: str,
        interpretation: Dict[str, Any],
        response: str,
        confidence: float,
        uncertainty: float
    ):

        record = {

            "timestamp":
                self._timestamp(),

            "content":
                content,

            "interpretation":
                interpretation,

            "response":
                response,

            "confidence":
                confidence,

            "uncertainty":
                uncertainty
        }

        self._append_jsonl(
            self.episodic_file,
            record
        )

        return record

    def load_episodes(self):

        return self._read_jsonl(
            self.episodic_file
        )

    def search_episodes(
        self,
        query: str
    ):

        query_tokens = {
            token.lower()
            for token in query.split()
            if len(token) > 3
        }

        if not query_tokens:

            return []

        results = []

        for episode in self.load_episodes():

            content = str(
                episode.get(
                    "content",
                    ""
                )
            ).lower()

            content_tokens = set(
                content.split()
            )

            overlap = (
                query_tokens
                & content_tokens
            )

            if overlap:

                score = (
                    len(overlap)
                    / len(query_tokens)
                )

                result = dict(
                    episode
                )

                result[
                    "retrieval_score"
                ] = round(
                    score,
                    3
                )

                results.append(
                    result
                )

        results.sort(
            key=lambda item:
                item.get(
                    "retrieval_score",
                    0
                ),
            reverse=True
        )

        return results

    def add_concept(
        self,
        name: str,
        concept_type: str = "unknown",
        source: str = "internal"
    ):

        key = name.lower().strip()

        if not key:

            return None

        existing = (
            self.semantic[
                "concepts"
            ].get(
                key
            )
        )

        if existing:

            existing[
                "observations"
            ] += 1

            existing[
                "last_seen"
            ] = self._timestamp()

        else:

            self.semantic[
                "concepts"
            ][key] = {

                "name":
                    name,

                "type":
                    concept_type,

                "observations":
                    1,

                "confidence":
                    0.5,

                "source":
                    source,

                "first_seen":
                    self._timestamp(),

                "last_seen":
                    self._timestamp()
            }

        self._save_semantic()

        return self.semantic[
            "concepts"
        ][key]

    def add_relationship(
        self,
        subject: str,
        relation: str,
        object_: str,
        confidence: float = 0.5,
        source: str = "internal"
    ):

        relationship = {

            "subject":
                subject,

            "relation":
                relation,

            "object":
                object_,

            "confidence":
                confidence,

            "source":
                source,

            "timestamp":
                self._timestamp()
        }

        if relationship not in (
            self.semantic[
                "relationships"
            ]
        ):

            self.semantic[
                "relationships"
            ].append(
                relationship
            )

            self._save_semantic()

        return relationship

    def save_trace(
        self,
        trace: Dict[str, Any]
    ):

        self._append_jsonl(
            self.trace_file,
            trace
        )

    def get_statistics(self):

        return {

            "episodes":
                len(
                    self.load_episodes()
                ),

            "concepts":
                len(
                    self.semantic[
                        "concepts"
                    ]
                ),

            "relationships":
                len(
                    self.semantic[
                        "relationships"
                    ]
                ),

            "traces":
                len(
                    self._read_jsonl(
                        self.trace_file
                    )
                )
        }

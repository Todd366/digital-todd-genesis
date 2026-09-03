from __future__ import annotations

import json
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4


def utc_now():
    return datetime.now(timezone.utc).isoformat()


class KnowledgeGraph:

    def __init__(
        self,
        storage_path="data/knowledge_graph/graph.jsonl"
    ):

        self.storage_path = Path(storage_path)

        self.storage_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )


    def add_node(
        self,
        node_type,
        name,
        properties=None
    ):

        node = {

            "id": str(uuid4()),

            "type": node_type,

            "name": name,

            "properties": properties or {},

            "created_at": utc_now()

        }

        self._append(node)

        return node


    def add_edge(
        self,
        source_id,
        relationship,
        target_id
    ):

        edge = {

            "id": str(uuid4()),

            "type": "relationship",

            "source": source_id,

            "relationship": relationship,

            "target": target_id,

            "created_at": utc_now()

        }

        self._append(edge)

        return edge


    def _append(self, record):

        with self.storage_path.open(
            "a",
            encoding="utf-8"
        ) as f:

            f.write(
                json.dumps(
                    record,
                    ensure_ascii=False
                )
                + "\n"
            )


    def all_records(self):

        if not self.storage_path.exists():

            return []

        records = []

        with self.storage_path.open(
            "r",
            encoding="utf-8"
        ) as f:

            for line in f:

                line = line.strip()

                if line:

                    records.append(
                        json.loads(line)
                    )

        return records


    def search(self, text):

        text = text.lower()

        results = []

        for record in self.all_records():

            searchable = json.dumps(
                record,
                ensure_ascii=False
            ).lower()

            if text in searchable:

                results.append(record)

        return results

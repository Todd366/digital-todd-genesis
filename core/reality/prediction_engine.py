from __future__ import annotations

import json
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4


def utc_now():

    return datetime.now(
        timezone.utc
    ).isoformat()


class PredictionEngine:

    def __init__(
        self,
        storage_path="data/predictions/predictions.jsonl"
    ):

        self.storage_path = Path(
            storage_path
        )

        self.storage_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )


    def create(
        self,
        hypothesis_id,
        prediction,
        confidence
    ):

        record = {

            "id":
                str(uuid4()),

            "hypothesis_id":
                hypothesis_id,

            "prediction":
                prediction,

            "confidence":
                confidence,

            "status":
                "pending",

            "created_at":
                utc_now()

        }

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

        return record


    def all(self):

        if not self.storage_path.exists():

            return []

        results = []

        with self.storage_path.open(
            "r",
            encoding="utf-8"
        ) as f:

            for line in f:

                if line.strip():

                    results.append(
                        json.loads(line)
                    )

        return results

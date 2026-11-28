from __future__ import annotations

import json
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4
from core.paths import dt_path


def utc_now():

    return datetime.now(
        timezone.utc
    ).isoformat()


class ErrorEngine:

    def __init__(
        self,
        storage_path=dt_path("data/errors/errors.jsonl")
    ):

        self.storage_path = Path(
            storage_path
        )

        self.storage_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )


    def record(
        self,
        prediction_id,
        expected,
        actual,
        explanation=""
    ):

        error = {

            "id":
                str(uuid4()),

            "prediction_id":
                prediction_id,

            "expected":
                expected,

            "actual":
                actual,

            "explanation":
                explanation,

            "created_at":
                utc_now()

        }

        with self.storage_path.open(
            "a",
            encoding="utf-8"
        ) as f:

            f.write(
                json.dumps(
                    error,
                    ensure_ascii=False
                )
                + "\n"
            )

        return error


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

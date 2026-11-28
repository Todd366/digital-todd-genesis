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


class ContradictionEngine:

    def __init__(
        self,
        storage_path=dt_path("data/contradictions/contradictions.jsonl")
    ):

        self.storage_path = Path(
            storage_path
        )

        self.storage_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )


    def register(
        self,
        claim_a,
        claim_b,
        reason
    ):

        contradiction = {

            "id":
                str(uuid4()),

            "claim_a":
                claim_a,

            "claim_b":
                claim_b,

            "reason":
                reason,

            "status":
                "unresolved",

            "created_at":
                utc_now()

        }

        with self.storage_path.open(
            "a",
            encoding="utf-8"
        ) as f:

            f.write(
                json.dumps(
                    contradiction,
                    ensure_ascii=False
                )
                + "\n"
            )

        return contradiction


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

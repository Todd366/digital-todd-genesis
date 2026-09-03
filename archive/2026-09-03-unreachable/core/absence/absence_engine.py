from __future__ import annotations

import json
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4


def utc_now():

    return datetime.now(
        timezone.utc
    ).isoformat()


class AbsenceEngine:

    def __init__(
        self,
        storage_path="data/absence/absence.jsonl"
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
        subject,
        expected,
        reason
    ):

        record = {

            "id":
                str(uuid4()),

            "subject":
                subject,

            "expected":
                expected,

            "reason":
                reason,

            "status":
                "unverified_absence",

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

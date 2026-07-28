from __future__ import annotations

import json
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4


def utc_now():

    return datetime.now(
        timezone.utc
    ).isoformat()


class HypothesisEngine:

    def __init__(
        self,
        storage_path="data/hypotheses/hypotheses.jsonl"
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
        statement,
        evidence_ids=None,
        confidence=0.30
    ):

        hypothesis = {

            "id":
                str(uuid4()),

            "statement":
                statement,

            "status":
                "unverified",

            "confidence":
                confidence,

            "evidence_ids":
                evidence_ids or [],

            "created_at":
                utc_now(),

            "revision":
                0

        }

        self._save(
            hypothesis
        )

        return hypothesis


    def update_confidence(
        self,
        hypothesis_id,
        confidence,
        reason
    ):

        hypotheses = self.all()

        for hypothesis in hypotheses:

            if hypothesis["id"] == hypothesis_id:

                hypothesis[
                    "confidence"
                ] = max(
                    0.0,
                    min(
                        1.0,
                        confidence
                    )
                )

                hypothesis[
                    "revision"
                ] += 1

                hypothesis[
                    "last_update_reason"
                ] = reason

                hypothesis[
                    "updated_at"
                ] = utc_now()


        self.storage_path.unlink(
            missing_ok=True
        )

        for hypothesis in hypotheses:

            self._save(
                hypothesis
            )


    def all(self):

        if not self.storage_path.exists():

            return []

        results = []

        with self.storage_path.open(
            "r",
            encoding="utf-8"
        ) as f:

            for line in f:

                line = line.strip()

                if line:

                    results.append(
                        json.loads(line)
                    )

        return results


    def _save(
        self,
        hypothesis
    ):

        with self.storage_path.open(
            "a",
            encoding="utf-8"
        ) as f:

            f.write(
                json.dumps(
                    hypothesis,
                    ensure_ascii=False
                )
                + "\n"
            )

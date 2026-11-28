import json
from pathlib import Path
from datetime import datetime, timezone
from core.paths import dt_path


def utc_now():
    return datetime.now(
        timezone.utc
    ).isoformat()


class HypothesisEvolution:

    def __init__(
        self,
        storage_path=dt_path("data/hypothesis_evolution.jsonl")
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
        hypothesis_id,
        event,
        delta,
        reason
    ):

        entry = {

            "hypothesis_id":
                hypothesis_id,

            "event":
                event,

            "confidence_delta":
                delta,

            "reason":
                reason,

            "timestamp":
                utc_now()
        }


        with self.storage_path.open(
            "a",
            encoding="utf-8"
        ) as f:

            f.write(
                json.dumps(entry)
                + "\n"
            )


        return entry


    def history(
        self,
        hypothesis_id=None
    ):

        if not self.storage_path.exists():

            return []


        results = []

        with self.storage_path.open(
            encoding="utf-8"
        ) as f:

            for line in f:

                if line.strip():

                    item = json.loads(line)

                    if (
                        hypothesis_id is None
                        or
                        item["hypothesis_id"]
                        == hypothesis_id
                    ):

                        results.append(
                            item
                        )

        return results

import json
from pathlib import Path
from datetime import datetime, timezone
from core.paths import dt_path


class HealthHistory:

    def __init__(
        self,
        storage_path=dt_path("data/system_health/history.jsonl")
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
        snapshot
    ):

        entry = {

            "timestamp":
                datetime.now(
                    timezone.utc
                ).isoformat(),

            "health":
                snapshot

        }


        with self.storage_path.open(
            "a",
            encoding="utf-8"
        ) as f:

            f.write(
                json.dumps(
                    entry
                )
                + "\n"
            )


        return entry


    def history(self):

        if not self.storage_path.exists():

            return []


        results = []

        with self.storage_path.open(
            encoding="utf-8"
        ) as f:

            for line in f:

                if line.strip():

                    results.append(
                        json.loads(line)
                    )

        return results

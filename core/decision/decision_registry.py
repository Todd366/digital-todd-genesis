import json
from pathlib import Path
from datetime import datetime, timezone
from core.paths import dt_path


class DecisionRegistry:


    def __init__(
        self,
        path=dt_path("data/decisions.jsonl")
    ):

        self.path = Path(path)

        self.path.parent.mkdir(
            parents=True,
            exist_ok=True
        )


    def record(
        self,
        decision,
        reason,
        evidence=None
    ):

        entry = {

            "decision":
                decision,

            "reason":
                reason,

            "evidence":
                evidence or [],

            "timestamp":
                datetime.now(
                    timezone.utc
                ).isoformat(),

            "status":
                "active"

        }


        with self.path.open(
            "a",
            encoding="utf-8"
        ) as f:

            f.write(
                json.dumps(entry)
                + "\n"
            )


        return entry


    def history(self):

        if not self.path.exists():

            return []


        with self.path.open(
            encoding="utf-8"
        ) as f:

            return [
                json.loads(line)
                for line in f
                if line.strip()
            ]

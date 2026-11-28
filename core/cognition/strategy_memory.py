import json
from pathlib import Path
from core.paths import dt_path


class StrategyMemory:

    def __init__(
        self,
        path=dt_path("data/strategy_memory.jsonl")
    ):

        self.path = Path(path)

        self.path.parent.mkdir(
            parents=True,
            exist_ok=True
        )


    def record(
        self,
        strategy
    ):

        with self.path.open(
            "a",
            encoding="utf-8"
        ) as f:

            f.write(
                json.dumps(strategy)
                + "\n"
            )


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

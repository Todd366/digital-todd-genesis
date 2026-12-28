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
        self.read_errors = []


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
        self.read_errors = []

        if not self.path.exists():
            return []

        records = []
        with self.path.open("rb") as file:
            for line_number, raw_line in enumerate(file, start=1):
                try:
                    line = raw_line.decode("utf-8").strip()
                except UnicodeDecodeError as exc:
                    self.read_errors.append({
                        "line": line_number,
                        "error": f"invalid UTF-8: {exc}",
                    })
                    continue

                if not line:
                    continue

                try:
                    record = json.loads(line)
                    if not isinstance(record, dict):
                        raise ValueError("strategy record must be a JSON object")
                    records.append(record)
                except (json.JSONDecodeError, ValueError) as exc:
                    self.read_errors.append({
                        "line": line_number,
                        "error": str(exc),
                    })

        return records

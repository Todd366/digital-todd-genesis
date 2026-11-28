import json
from pathlib import Path
from datetime import datetime, timezone
from core.paths import dt_path


class ContextManager:

    def __init__(
        self,
        path=dt_path("data/memory/context.json")
    ):

        self.path = Path(path)

        self.path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.data = self._load()


    def _load(self):

        if not self.path.exists():

            return {
                "short_term": [],
                "working_memory": [],
                "long_term": []
            }


        try:

            with self.path.open(
                encoding="utf-8"
            ) as f:

                return json.load(f)

        except Exception:

            return {
                "short_term": [],
                "working_memory": [],
                "long_term": []
            }


    def _save(self):

        with self.path.open(
            "w",
            encoding="utf-8"
        ) as f:

            json.dump(
                self.data,
                f,
                indent=2,
                ensure_ascii=False
            )


    def add(
        self,
        category,
        information,
        importance=0.5
    ):

        entry = {

            "information":
                information,

            "importance":
                importance,

            "timestamp":
                datetime.now(
                    timezone.utc
                ).isoformat()

        }


        if category not in self.data:

            self.data[category] = []


        self.data[category].append(
            entry
        )


        self._save()


        return entry


    def retrieve(
        self,
        category=None
    ):

        if category:

            return self.data.get(
                category,
                []
            )

        return self.data

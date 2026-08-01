import json
from pathlib import Path
from datetime import datetime, timezone


class MemoryEngine:


    def __init__(
        self,
        path="core/memory/todd_memory.json"
    ):

        self.path = Path(path)

        if not self.path.exists():

            self.path.write_text(
                "[]",
                encoding="utf-8"
            )


    def load(self):

        try:

            return json.loads(
                self.path.read_text(
                    encoding="utf-8"
                )
            )

        except Exception:

            return []



    def store(
        self,
        event
    ):

        memory = self.load()


        memory.append(

            {
                "timestamp":
                    datetime.now(
                        timezone.utc
                    ).isoformat(),

                "event":
                    event
            }

        )


        self.path.write_text(

            json.dumps(
                memory,
                indent=2
            ),

            encoding="utf-8"

        )


    def search(
        self,
        keyword
    ):

        memory = self.load()


        return [

            item for item in memory

            if keyword.lower()
            in str(item).lower()

        ]

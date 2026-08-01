import json
from pathlib import Path
from datetime import datetime, timezone


class KnowledgeEngine:


    def __init__(
        self,
        path="core/knowledge/todd_knowledge.json"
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



    def assimilate(
        self,
        observation
    ):

        knowledge = self.load()


        entry = {

            "timestamp":
                datetime.now(
                    timezone.utc
                ).isoformat(),

            "observation":
                observation,

            "confidence":
                50,

            "status":
                "learned"

        }


        knowledge.append(
            entry
        )


        self.path.write_text(

            json.dumps(
                knowledge,
                indent=2
            ),

            encoding="utf-8"

        )


        return entry



    def search(
        self,
        term
    ):

        knowledge = self.load()


        return [

            item for item in knowledge

            if term.lower()
            in str(item).lower()

        ]

from datetime import datetime, timezone


class KnowledgeAssimilator:


    def __init__(
        self,
        graph,
        memory
    ):

        self.graph = graph
        self.memory = memory


    def assimilate(
        self,
        information,
        source="conversation"
    ):

        stored = {

            "information":
                information,

            "source":
                source,

            "timestamp":
                datetime.now(
                    timezone.utc
                ).isoformat()

        }


        self.memory.store_insight(
            stored
        )


        return stored

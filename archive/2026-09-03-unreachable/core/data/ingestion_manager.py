from core.data.chunk_processor import ChunkProcessor
from core.data.priority_filter import PriorityFilter


class IngestionManager:


    def __init__(self):

        self.chunker = (
            ChunkProcessor()
        )

        self.filter = (
            PriorityFilter()
        )


    def ingest(
        self,
        data
    ):

        chunks = (
            self.chunker.split(
                data
            )
        )


        valuable = (
            self.filter.filter(
                chunks
            )
        )


        return {

            "received_chunks":
                len(chunks),

            "valuable_chunks":
                len(valuable),

            "data":
                valuable

        }

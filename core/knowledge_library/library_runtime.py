"""
Digital Todd Genesis
Knowledge Library Runtime v1.0

Connects:

    DOCUMENT INGESTION
        ->
    KNOWLEDGE INDEX
        ->
    RETRIEVAL
        ->
    LEARNING INPUT

Responsibilities:

- Ingest new documents
- Rebuild the searchable knowledge index
- Retrieve relevant source material
- Preserve provenance
- Track learning cycles
- Provide runtime statistics

This layer does not treat retrieved information as automatically true.
Retrieved information becomes evidence for the cognitive system to evaluate.
"""

from datetime import datetime, timezone
from typing import Any, Dict, List

from core.knowledge_library.document_ingestor import (
    DocumentIngestor
)

from core.knowledge_library.library_index import (
    KnowledgeLibraryIndex
)
from core.paths import dt_path


class KnowledgeLibraryRuntime:

    def __init__(
        self,
        incoming_path: str = (
            dt_path("data/library/incoming")
        ),
        processed_path: str = (
            dt_path("data/library/processed")
        ),
        failed_path: str = (
            dt_path("data/library/failed")
        ),
        library_index_path: str = (
            dt_path("data/library/library_index.json")
        ),
        knowledge_index_path: str = (
            dt_path("data/library/knowledge_index.json")
        )
    ):

        self.ingestor = (
            DocumentIngestor(
                incoming_path=incoming_path,
                processed_path=processed_path,
                failed_path=failed_path,
                index_path=library_index_path
            )
        )

        self.index = (
            KnowledgeLibraryIndex(
                library_index_path=(
                    library_index_path
                ),
                knowledge_index_path=(
                    knowledge_index_path
                )
            )
        )

        self.learning_cycles = 0

        self.documents_processed = 0

        self.last_ingestion = None

        self.last_rebuild = None

    def timestamp(self):

        return datetime.now(
            timezone.utc
        ).isoformat()

    def ingest_new_documents(self):

        results = (
            self.ingestor.ingest_all()
        )

        successful = sum(

            1

            for result in results

            if result.get(
                "status"
            )
            == "ingested"

        )

        duplicates = sum(

            1

            for result in results

            if result.get(
                "status"
            )
            == "duplicate"

        )

        failed = sum(

            1

            for result in results

            if result.get(
                "status"
            )
            == "failed"

        )

        self.documents_processed += (
            successful
        )

        self.last_ingestion = (
            self.timestamp()
        )

        return {

            "timestamp":
                self.last_ingestion,

            "results":
                results,

            "ingested":
                successful,

            "duplicates":
                duplicates,

            "failed":
                failed,

            "total_scanned":
                len(
                    results
                )
        }

    def rebuild_index(self):

        result = (
            self.index.rebuild()
        )

        self.last_rebuild = (
            self.timestamp()
        )

        return {

            "timestamp":
                self.last_rebuild,

            "statistics":
                result
        }

    def synchronize(self):

        ingestion = (
            self.ingest_new_documents()
        )

        if ingestion.get("ingested", 0) > 0:

            rebuild = (
                self.rebuild_index()
            )

        else:

            rebuild = {
                "timestamp": self.last_rebuild,
                "statistics": {
                    "skipped": True,
                    "reason": "no new documents ingested",
                },
            }

        self.learning_cycles += 1

        return {

            "cycle":
                self.learning_cycles,

            "ingestion":
                ingestion,

            "rebuild":
                rebuild,

            "timestamp":
                self.timestamp()
        }

    def retrieve(
        self,
        query: str,
        limit: int = 10
    ):

        results = (
            self.index.search(
                query=query,
                limit=limit
            )
        )

        enriched = []

        for result in results:

            item = dict(
                result
            )

            item[
                "provenance"
            ] = {

                "source_type":
                    "knowledge_library",

                "document_id":
                    result.get(
                        "document_id"
                    ),

                "filename":
                    result.get(
                        "filename"
                    ),

                "chunk_id":
                    result.get(
                        "chunk_id"
                    ),

                "retrieval_score":
                    result.get(
                        "retrieval_score",
                        0.0
                    )
            }

            item[
                "evidence_status"
            ] = (
                "unverified_source_material"
            )

            enriched.append(
                item
            )

        return enriched

    def retrieve_for_learning(
        self,
        query: str,
        limit: int = 10
    ):

        results = (
            self.retrieve(
                query=query,
                limit=limit
            )
        )

        learning_inputs = []

        for result in results:

            learning_inputs.append({

                "content":
                    result.get(
                        "content",
                        ""
                    ),

                "source":
                    "knowledge_library",

                "document_id":
                    result.get(
                        "document_id"
                    ),

                "filename":
                    result.get(
                        "filename"
                    ),

                "chunk_id":
                    result.get(
                        "chunk_id"
                    ),

                "retrieval_score":
                    result.get(
                        "retrieval_score",
                        0.0
                    ),

                "matched_concepts":
                    result.get(
                        "matched_concepts",
                        []
                    ),

                "verified":
                    False

            })

        return learning_inputs

    def search_concept(
        self,
        concept: str
    ):

        return (
            self.index.get_concept(
                concept
            )
        )

    def document_chunks(
        self,
        document_id: str
    ):

        return (
            self.index.get_document_chunks(
                document_id
            )
        )

    def statistics(self):

        ingestion_statistics = (
            self.ingestor.statistics()
        )

        index_statistics = (
            self.index.statistics()
        )

        return {

            "learning_cycles":
                self.learning_cycles,

            "documents_processed":
                self.documents_processed,

            "last_ingestion":
                self.last_ingestion,

            "last_rebuild":
                self.last_rebuild,

            "ingestion":
                ingestion_statistics,

            "index":
                index_statistics
        }

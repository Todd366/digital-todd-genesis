"""
Digital Todd Genesis
Autonomous Evolution Engine v1.1

Bounded autonomous knowledge-evolution pipeline.

Pipeline:

    SCAN
      ->
    INGEST
      ->
    INDEX
      ->
    DISCOVER
      ->
    IDENTIFY GAPS
      ->
    RETRIEVE EVIDENCE
      ->
    PROCESS LEARNING INPUT
      ->
    RECORD LEARNING
      ->
    MEASURE
      ->
    PERSIST

Retrieved information remains unverified source material
until evaluated by the cognitive system.
"""

import json

from datetime import datetime, timezone

from pathlib import Path

from typing import Any, Dict


from core.knowledge_library.library_runtime import (
    KnowledgeLibraryRuntime
)

from core.knowledge_learning.learning_processor import (
    KnowledgeLearningProcessor
)

from core.knowledge_learning.verification_engine import (
    KnowledgeVerificationEngine
)


class AutonomousEvolutionEngine:

    def __init__(
        self,
        evolution_log_path: str = (
            "data/autonomous_evolution/"
            "evolution_log.jsonl"
        )
    ):

        self.library = (
            KnowledgeLibraryRuntime()
        )

        self.learning_processor = (
            KnowledgeLearningProcessor()
        )

        self.verification_engine = (
            KnowledgeVerificationEngine()
        )

        self.evolution_log_path = Path(
            evolution_log_path
        )

        self.evolution_log_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.total_cycles = 0

        self.total_documents_seen = 0

        self.total_new_documents = 0

        self.total_learning_inputs = 0

        self.total_learning_records = 0

        self.total_knowledge_gaps = 0

        self.last_cycle = None


    def timestamp(self):

        return datetime.now(
            timezone.utc
        ).isoformat()


    def _append_log(
        self,
        record: Dict[str, Any]
    ):

        with self.evolution_log_path.open(
            "a",
            encoding="utf-8"
        ) as file:

            file.write(
                json.dumps(
                    record,
                    ensure_ascii=False
                )
                + "\n"
            )


    def _extract_learning_inputs(
        self,
        documents
    ):

        learning_inputs = []

        for document in documents:

            content = document.get(
                "content",
                ""
            )

            if not content.strip():

                continue

            concepts = []

            for word in content.split():

                cleaned = (
                    word
                    .strip(
                        ".,!?;:()[]{}\"'"
                    )
                    .lower()
                )

                if (
                    len(cleaned) > 3
                    and cleaned not in concepts
                ):

                    concepts.append(
                        cleaned
                    )

                if len(concepts) >= 25:

                    break

            learning_inputs.append({

                "document_id":
                    document.get(
                        "document_id"
                    ),

                "filename":
                    document.get(
                        "filename"
                    ),

                "concepts":
                    concepts,

                "content_length":
                    len(
                        content
                    ),

                "source":
                    "knowledge_library",

                "verified":
                    False

            })

        return learning_inputs


    def _discover_knowledge_gaps(
        self,
        learning_inputs
    ):
        """
        Identify meaningful knowledge gaps instead of treating
        every extracted word as an independent knowledge gap.

        Gap categories:

        - unsupported_claim
        - missing_provenance
        - ambiguous_concept
        - empty_concept_set

        Priority:

        - high
        - medium
        - low

        Retrieved material remains unverified until evaluated.
        """

        gaps = []

        structural_words = {
            "about",
            "after",
            "again",
            "also",
            "associated",
            "assigned",
            "before",
            "being",
            "between",
            "could",
            "does",
            "each",
            "from",
            "future",
            "into",
            "more",
            "other",
            "should",
            "some",
            "split",
            "such",
            "than",
            "that",
            "their",
            "these",
            "those",
            "through",
            "under",
            "using",
            "were",
            "what",
            "when",
            "where",
            "which",
            "while",
            "with",
        }

        claim_markers = {
            "is",
            "are",
            "was",
            "were",
            "means",
            "contains",
            "stores",
            "supports",
            "requires",
            "should",
            "must",
            "can",
            "will",
            "has",
            "have",
            "uses",
            "provides",
            "creates",
            "produces",
            "discovers",
            "records",
            "preserves",
        }

        for item in learning_inputs:

            concepts = item.get(
                "concepts",
                []
            )

            document_id = item.get(
                "document_id"
            )

            filename = item.get(
                "filename"
            )

            content = item.get(
                "content",
                ""
            )

            if not concepts:

                gaps.append({

                    "gap_id":
                        f"gap-{document_id}-empty",

                    "type":
                        "empty_concept_set",

                    "priority":
                        "medium",

                    "document_id":
                        document_id,

                    "filename":
                        filename,

                    "question":
                        "What meaningful concepts and claims "
                        "are contained in this document?",

                    "status":
                        "requires_evaluation"

                })

                continue


            meaningful_concepts = [

                concept

                for concept in concepts

                if (
                    len(concept) > 3
                    and concept not in structural_words
                )

            ]


            if not meaningful_concepts:

                gaps.append({

                    "gap_id":
                        f"gap-{document_id}-concepts",

                    "type":
                        "ambiguous_concept",

                    "priority":
                        "low",

                    "document_id":
                        document_id,

                    "filename":
                        filename,

                    "question":
                        "What meaningful concepts are represented "
                        "by this document?",

                    "status":
                        "requires_evaluation"

                })


            sentences = [

                sentence.strip()

                for sentence in content.replace(
                    "\\n",
                    " "
                ).split(".")

                if sentence.strip()

            ]


            for index, sentence in enumerate(
                sentences
            ):

                words = sentence.lower().split()

                if not words:

                    continue

                has_claim_marker = any(

                    marker in words

                    for marker in claim_markers

                )

                if not has_claim_marker:

                    continue


                sentence_concepts = [

                    concept

                    for concept in meaningful_concepts

                    if concept in words

                ]


                if not sentence_concepts:

                    continue


                gaps.append({

                    "gap_id":
                        (
                            f"gap-"
                            f"{document_id}-"
                            f"claim-{index}"
                        ),

                    "type":
                        "unsupported_claim",

                    "priority":
                        "high",

                    "document_id":
                        document_id,

                    "filename":
                        filename,

                    "claim":
                        sentence,

                    "concepts":
                        sentence_concepts,

                    "question":
                        (
                            "What independent evidence supports "
                            f"or contradicts this claim: "
                            f"'{sentence}'?"
                        ),

                    "status":
                        "requires_evaluation"

                })


            if not item.get(
                "provenance"
            ):

                gaps.append({

                    "gap_id":
                        f"gap-{document_id}-provenance",

                    "type":
                        "missing_provenance",

                    "priority":
                        "high",

                    "document_id":
                        document_id,

                    "filename":
                        filename,

                    "question":
                        (
                            "What is the original source, "
                            "authorship, publication date, "
                            "and provenance of this material?"
                        ),

                    "status":
                        "requires_evaluation"

                })


        return gaps


    def _retrieve_evidence(
        self,
        learning_input,
        limit=5
    ):

        concepts = (
            learning_input.get(
                "concepts",
                []
            )
        )

        query = " ".join(
            concepts[:10]
        )

        if not query.strip():

            return []

        return (
            self.library
            .retrieve_for_learning(
                query=query,
                limit=limit
            )
        )


    def _process_learning_inputs(
        self,
        learning_inputs,
        knowledge_gaps
    ):
        """
        Process learning inputs while preserving the intelligent
        knowledge gaps identified by the evolution engine.

        Gaps are associated with their originating document so
        the learning processor receives the same structured
        evaluation targets discovered during the evolution cycle.
        """

        learning_records = []

        gaps_by_document = {}

        for gap in knowledge_gaps:

            document_id = gap.get(
                "document_id"
            )

            if not document_id:

                continue

            gaps_by_document.setdefault(
                document_id,
                []
            ).append(
                gap
            )

        for learning_input in learning_inputs:

            document_id = learning_input.get(
                "document_id"
            )

            learning_input_with_gaps = dict(
                learning_input
            )

            learning_input_with_gaps[
                "knowledge_gaps"
            ] = gaps_by_document.get(
                document_id,
                []
            )

            evidence_items = (
                self._retrieve_evidence(
                    learning_input_with_gaps,
                    limit=5
                )
            )

            learning_record = (
                self.learning_processor
                .process_learning_input(
                    learning_input_with_gaps,
                    evidence_items
                )
            )

            learning_records.append(
                learning_record
            )

        return learning_records


    def _verify_learning_records(
        self,
        learning_records
    ):
        """
        Verify learning records after they have been created.

        Learning records remain immutable. Verification produces
        separate audit records that preserve the distinction
        between retrieved learning material and later evaluation.
        """

        verification_records = []

        for learning_record in learning_records:

            verification_record = (
                self.verification_engine
                .verify_learning_record(
                    learning_record
                )
            )

            verification_records.append(
                verification_record
            )

        return verification_records


    def _build_evolution_record(
        self,
        cycle_id,
        synchronization,
        learning_inputs,
        knowledge_gaps,
        learning_records,
        verification_records,
        library_statistics
    ):

        return {

            "cycle_id":
                cycle_id,

            "timestamp":
                self.timestamp(),

            "event":
                "autonomous_evolution_cycle",

            "synchronization":
                synchronization,

            "learning_inputs":
                len(
                    learning_inputs
                ),

            "knowledge_gaps":
                len(
                    knowledge_gaps
                ),

            "learning_records":
                len(
                    learning_records
                ),

            "verification_records":
                len(
                    verification_records
                ),

            "verification_statistics":
                self.verification_engine.statistics(),

            "library_statistics":
                library_statistics,

            "learning_processor_statistics":
                self.learning_processor.statistics(),

            "status":
                "completed"

        }


    def evolve_once(
        self
    ):

        self.total_cycles += 1

        cycle_id = (
            f"evolution-"
            f"{self.total_cycles}-"
            f"{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}"
        )


        synchronization = (
            self.library.synchronize()
        )


        ingestion = (
            synchronization.get(
                "ingestion",
                {}
            )
        )


        self.total_new_documents += (
            ingestion.get(
                "ingested",
                0
            )
        )


        self.total_documents_seen += (
            ingestion.get(
                "total_scanned",
                0
            )
        )


        documents = (
            self.library.ingestor
            .get_documents()
        )


        learning_inputs = (
            self._extract_learning_inputs(
                documents
            )
        )


        self.total_learning_inputs += (
            len(
                learning_inputs
            )
        )


        knowledge_gaps = (
            self._discover_knowledge_gaps(
                learning_inputs
            )
        )


        self.total_knowledge_gaps += (
            len(
                knowledge_gaps
            )
        )


        learning_records = (
            self._process_learning_inputs(
                learning_inputs,
                knowledge_gaps
            )
        )


        self.total_learning_records += (
            len(
                learning_records
            )
        )


        verification_records = (
            self._verify_learning_records(
                learning_records
            )
        )


        record = (
            self._build_evolution_record(

                cycle_id,

                synchronization,

                learning_inputs,

                knowledge_gaps,

                learning_records,

                verification_records,

                self.library.statistics()

            )
        )


        self._append_log(
            record
        )


        self.last_cycle = record


        return {

            "cycle_id":
                cycle_id,

            "status":
                "completed",

            "new_documents":
                ingestion.get(
                    "ingested",
                    0
                ),

            "duplicates":
                ingestion.get(
                    "duplicates",
                    0
                ),

            "failed":
                ingestion.get(
                    "failed",
                    0
                ),

            "learning_inputs":
                len(
                    learning_inputs
                ),

            "knowledge_gaps":
                len(
                    knowledge_gaps
                ),

            "learning_records":
                len(
                    learning_records
                ),

            "verification_records":
                len(
                    verification_records
                ),

            "verification":
                self.verification_engine.statistics(),

            "library":
                self.library.statistics(),

            "learning_processor":
                self.learning_processor.statistics(),

            "verification":
                self.verification_engine.statistics()

        }


    def retrieve_learning_material(
        self,
        query: str,
        limit: int = 10
    ):

        return (
            self.library
            .retrieve_for_learning(
                query=query,
                limit=limit
            )
        )


    def statistics(
        self
    ):

        return {

            "total_evolution_cycles":
                self.total_cycles,

            "total_documents_seen":
                self.total_documents_seen,

            "total_new_documents":
                self.total_new_documents,

            "total_learning_inputs":
                self.total_learning_inputs,

            "total_learning_records":
                self.total_learning_records,

            "total_knowledge_gaps":
                self.total_knowledge_gaps,

            "last_cycle":
                self.last_cycle,

            "library":
                self.library.statistics(),

            "learning_processor":
                self.learning_processor.statistics()

        }

"""
Digital Todd Genesis
Knowledge Learning Processor v1.0

Connects:

    AUTONOMOUS EVOLUTION
        ->
    LEARNING INPUT
        ->
    EVIDENCE RETRIEVAL
        ->
    EVIDENCE EVALUATION
        ->
    LEARNING RECORD

The processor does not automatically treat retrieved source
material as truth.

It creates structured evaluation records that preserve:

- Source provenance
- Retrieval confidence
- Verification state
- Knowledge gaps
- Evaluation status
- Learning trace

This layer prepares evidence for later cognitive reasoning,
verification, contradiction detection, and knowledge-state updates.
"""

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List


class KnowledgeLearningProcessor:

    def __init__(
        self,
        learning_log_path: str = (
            "data/knowledge_learning/"
            "learning_records.jsonl"
        )
    ):

        self.learning_log_path = Path(
            learning_log_path
        )

        self.learning_log_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.total_learning_records = 0

        self.total_evidence_items = 0

        self.total_unverified_items = 0

        self.total_knowledge_gaps = 0

        self.last_record = None

    def timestamp(self):

        return datetime.now(
            timezone.utc
        ).isoformat()

    def _append_log(
        self,
        record: Dict[str, Any]
    ):

        with self.learning_log_path.open(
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

    def _evaluate_evidence(
        self,
        evidence: Dict[str, Any]
    ):

        verified = bool(
            evidence.get(
                "verified",
                False
            )
        )

        retrieval_score = float(
            evidence.get(
                "retrieval_score",
                0.0
            )
        )

        if verified:

            evaluation_status = (
                "verified_source"
            )

        elif retrieval_score >= 0.8:

            evaluation_status = (
                "high_relevance_unverified"
            )

        elif retrieval_score >= 0.4:

            evaluation_status = (
                "moderate_relevance_unverified"
            )

        elif retrieval_score > 0:

            evaluation_status = (
                "low_relevance_unverified"
            )

        else:

            evaluation_status = (
                "unverified_source"
            )

        return {

            "evaluation_status":
                evaluation_status,

            "verified":
                verified,

            "retrieval_score":
                retrieval_score,

            "requires_verification":
                not verified,

            "source":
                evidence.get(
                    "source",
                    "unknown"
                ),

            "provenance":
                evidence.get(
                    "provenance",
                    {}
                ),

            "document_id":
                evidence.get(
                    "document_id"
                ),

            "filename":
                evidence.get(
                    "filename"
                ),

            "chunk_id":
                evidence.get(
                    "chunk_id"
                ),

            "matched_concepts":
                evidence.get(
                    "matched_concepts",
                    []
                )

        }

    def evaluate_evidence(
        self,
        evidence_items: List[Dict[str, Any]]
    ):

        evaluations = []

        for evidence in evidence_items:

            evaluation = (
                self._evaluate_evidence(
                    evidence
                )
            )

            evaluation[
                "content"
            ] = evidence.get(
                "content",
                ""
            )

            evaluations.append(
                evaluation
            )

        return evaluations

    def _evaluate_knowledge_state(
        self,
        knowledge_gaps: List[Dict[str, Any]],
        evaluations: List[Dict[str, Any]]
    ):
        """
        Evaluate the current knowledge state using structured
        gaps and retrieved evidence.

        Retrieval relevance alone never establishes truth.

        Possible states:

        - verified
        - contradicted
        - insufficient_evidence
        - ambiguous
        """

        if not evaluations:

            return {
                "knowledge_state":
                    "insufficient_evidence",

                "evaluation_reason":
                    "No evidence was retrieved.",

                "supporting_evidence":
                    [],

                "contradicting_evidence":
                    [],

                "provenance_status":
                    "missing"
            }


        verified_items = [

            item

            for item in evaluations

            if item.get(
                "verified",
                False
            )

        ]


        provenance_complete = [

            item

            for item in evaluations

            if item.get(
                "provenance"
            )

        ]


        supporting_evidence = [

            item

            for item in verified_items

            if item.get(
                "evaluation_status"
            ) == "verified_source"

        ]


        contradicting_evidence = [

            item

            for item in evaluations

            if item.get(
                "contradicts",
                False
            )

        ]


        if contradicting_evidence:

            knowledge_state = (
                "contradicted"
            )

            evaluation_reason = (
                "Retrieved evidence contains "
                "explicitly contradictory material."
            )


        elif (
            supporting_evidence
            and len(provenance_complete)
            == len(supporting_evidence)
            and not knowledge_gaps
        ):

            knowledge_state = (
                "verified"
            )

            evaluation_reason = (
                "Evidence is explicitly verified, "
                "has provenance, and no unresolved "
                "knowledge gaps remain."
            )


        elif len(verified_items) > 1:

            knowledge_state = (
                "ambiguous"
            )

            evaluation_reason = (
                "Multiple verified evidence items "
                "require comparison before a stable "
                "knowledge state can be established."
            )


        else:

            knowledge_state = (
                "insufficient_evidence"
            )

            if knowledge_gaps:

                evaluation_reason = (
                    "Evidence was retrieved, but "
                    "one or more knowledge gaps remain "
                    "unresolved."
                )

            else:

                evaluation_reason = (
                    "Evidence was retrieved, but "
                    "independent verification is "
                    "not sufficient to establish truth."
                )


        if provenance_complete:

            provenance_status = (
                "available"
            )

        else:

            provenance_status = (
                "missing"
            )


        return {

            "knowledge_state":
                knowledge_state,

            "evaluation_reason":
                evaluation_reason,

            "supporting_evidence":
                [
                    item.get(
                        "chunk_id"
                    )
                    for item in supporting_evidence
                ],

            "contradicting_evidence":
                [
                    item.get(
                        "chunk_id"
                    )
                    for item in contradicting_evidence
                ],

            "provenance_status":
                provenance_status

        }


    def build_learning_record(
        self,
        learning_input: Dict[str, Any],
        evidence_items: List[Dict[str, Any]]
    ):
        """
        Build a structured learning record from an autonomous
        learning input and its retrieved evidence.

        Knowledge gaps are supplied by the autonomous evolution
        engine and preserved without regeneration.

        Retrieved evidence remains unverified unless explicitly
        marked as verified by the source or later evaluator.
        """

        evaluations = (
            self.evaluate_evidence(
                evidence_items
            )
        )

        knowledge_gaps = (
            learning_input.get(
                "knowledge_gaps",
                []
            )
        )

        knowledge_state = (
            self._evaluate_knowledge_state(
                knowledge_gaps,
                evaluations
            )
        )

        verified_evidence = [

            item

            for item in evaluations

            if item.get(
                "verified",
                False
            )

        ]

        unverified_evidence = [

            item

            for item in evaluations

            if not item.get(
                "verified",
                False
            )

        ]

        evaluation_status = (
            "verified"
            if knowledge_state.get(
                "knowledge_state"
            ) == "verified"

            else "requires_cognitive_evaluation"
        )

        learning_state = (

            "verified_learning"

            if knowledge_state.get(
                "knowledge_state"
            ) == "verified"

            else "evidence_collected_not_yet_verified"

        )

        record = {

            "learning_record_id":
                (
                    "learning-"
                    f"{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S%f')}"
                ),

            "timestamp":
                self.timestamp(),

            "source":
                "autonomous_evolution",

            "document_id":
                learning_input.get(
                    "document_id"
                ),

            "filename":
                learning_input.get(
                    "filename"
                ),

            "concepts":
                learning_input.get(
                    "concepts",
                    []
                ),

            "content_length":
                learning_input.get(
                    "content_length",
                    0
                ),

            "evidence_count":
                len(
                    evaluations
                ),

            "verified_evidence_count":
                len(
                    verified_evidence
                ),

            "unverified_evidence_count":
                len(
                    unverified_evidence
                ),

            "knowledge_gaps":
                knowledge_gaps,

            "knowledge_state":
                knowledge_state.get(
                    "knowledge_state"
                ),

            "evaluation_reason":
                knowledge_state.get(
                    "evaluation_reason"
                ),

            "supporting_evidence":
                knowledge_state.get(
                    "supporting_evidence",
                    []
                ),

            "contradicting_evidence":
                knowledge_state.get(
                    "contradicting_evidence",
                    []
                ),

            "provenance_status":
                knowledge_state.get(
                    "provenance_status"
                ),

            "evaluation_status":
                evaluation_status,

            "evidence":
                evaluations,

            "learning_state":
                learning_state

        }

        return record


    def process_learning_input(
        self,
        learning_input: Dict[str, Any],
        evidence_items: List[Dict[str, Any]]
    ):

        record = (
            self.build_learning_record(
                learning_input,
                evidence_items
            )
        )

        self._append_log(
            record
        )

        self.total_learning_records += 1

        self.total_evidence_items += (
            len(
                evidence_items
            )
        )

        self.total_unverified_items += sum(

            1

            for evidence in evidence_items

            if not evidence.get(
                "verified",
                False
            )

        )

        self.total_knowledge_gaps += (
            len(
                record[
                    "knowledge_gaps"
                ]
            )
        )

        self.last_record = record

        return record

    def statistics(self):

        return {

            "total_learning_records":
                self.total_learning_records,

            "total_evidence_items":
                self.total_evidence_items,

            "total_unverified_items":
                self.total_unverified_items,

            "total_knowledge_gaps":
                self.total_knowledge_gaps,

            "last_record":
                self.last_record

        }

"""
Digital Todd Genesis
Knowledge Verification Engine v1.0

Connects:

    LEARNING RECORD
        ->
    KNOWLEDGE GAP ANALYSIS
        ->
    EVIDENCE COMPARISON
        ->
    PROVENANCE ANALYSIS
        ->
    CONTRADICTION DETECTION
        ->
    VERIFICATION RESULT

The verification engine does not treat retrieval relevance
as proof of truth.

It produces a separate verification record so the original
learning record remains immutable and auditable.
"""

import json

from datetime import datetime, timezone

from pathlib import Path

from typing import Any, Dict, List


class KnowledgeVerificationEngine:

    def __init__(
        self,
        verification_log_path: str = (
            "data/knowledge_learning/"
            "verification_records.jsonl"
        )
    ):

        self.verification_log_path = Path(
            verification_log_path
        )

        self.verification_log_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.total_verifications = 0

        self.total_verified = 0

        self.total_contradicted = 0

        self.total_ambiguous = 0

        self.total_insufficient_evidence = 0

        self.last_record = None


    def timestamp(self):

        return datetime.now(
            timezone.utc
        ).isoformat()


    def _append_log(
        self,
        record: Dict[str, Any]
    ):

        with self.verification_log_path.open(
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


    def _has_provenance(
        self,
        evidence: Dict[str, Any]
    ):

        provenance = evidence.get(
            "provenance"
        )

        if not isinstance(
            provenance,
            dict
        ):

            return False

        meaningful_fields = (

            "source",

            "author",

            "publication_date",

            "url",

            "publisher"

        )

        return any(

            provenance.get(
                field
            )

            for field in meaningful_fields

        )


    def _evaluate_provenance(
        self,
        evidence_items: List[Dict[str, Any]]
    ):

        if not evidence_items:

            return {

                "status":
                    "missing",

                "evidence_with_provenance":
                    0,

                "evidence_without_provenance":
                    0

            }


        with_provenance = sum(

            1

            for evidence in evidence_items

            if self._has_provenance(
                evidence
            )

        )


        without_provenance = (

            len(
                evidence_items
            )

            - with_provenance

        )


        if with_provenance == len(
            evidence_items
        ):

            status = (
                "available"
            )

        elif with_provenance > 0:

            status = (
                "partial"
            )

        else:

            status = (
                "missing"
            )


        return {

            "status":
                status,

            "evidence_with_provenance":
                with_provenance,

            "evidence_without_provenance":
                without_provenance

        }


    def _detect_contradictions(
        self,
        evidence_items: List[Dict[str, Any]]
    ):

        contradictions = []

        for evidence in evidence_items:

            if evidence.get(
                "contradicts",
                False
            ):

                contradictions.append({

                    "chunk_id":
                        evidence.get(
                            "chunk_id"
                        ),

                    "document_id":
                        evidence.get(
                            "document_id"
                        ),

                    "filename":
                        evidence.get(
                            "filename"
                        ),

                    "content":
                        evidence.get(
                            "content",
                            ""
                        )

                })


        return contradictions


    def _count_verified_evidence(
        self,
        evidence_items: List[Dict[str, Any]]
    ):

        return sum(

            1

            for evidence in evidence_items

            if evidence.get(
                "verified",
                False
            )

        )


    def _determine_state(
        self,
        knowledge_gaps: List[Dict[str, Any]],
        evidence_items: List[Dict[str, Any]],
        contradictions: List[Dict[str, Any]]
    ):

        if contradictions:

            return (
                "contradicted",
                (
                    "One or more evidence items "
                    "explicitly contradict the "
                    "learning material."
                )
            )


        verified_count = (
            self._count_verified_evidence(
                evidence_items
            )
        )


        provenance = (
            self._evaluate_provenance(
                evidence_items
            )
        )


        if (

            verified_count > 0

            and provenance[
                "status"
            ] == "available"

            and not knowledge_gaps

        ):

            return (

                "verified",

                (
                    "Evidence is verified, provenance "
                    "is available, and no unresolved "
                    "knowledge gaps remain."
                )

            )


        if (

            verified_count > 1

            and knowledge_gaps

        ):

            return (

                "ambiguous",

                (
                    "Multiple verified evidence items "
                    "exist, but unresolved knowledge "
                    "gaps remain."
                )

            )


        return (

            "insufficient_evidence",

            (
                "Available evidence is not sufficient "
                "to establish a verified knowledge state."
            )

        )


    def verify_learning_record(
        self,
        learning_record: Dict[str, Any]
    ):

        knowledge_gaps = (
            learning_record.get(
                "knowledge_gaps",
                []
            )
        )

        evidence_items = (
            learning_record.get(
                "evidence",
                []
            )
        )


        contradictions = (
            self._detect_contradictions(
                evidence_items
            )
        )


        provenance = (
            self._evaluate_provenance(
                evidence_items
            )
        )


        knowledge_state, reason = (
            self._determine_state(

                knowledge_gaps,

                evidence_items,

                contradictions

            )
        )


        verification_record = {

            "verification_record_id":
                (
                    "verification-"
                    f"{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S%f')}"
                ),

            "timestamp":
                self.timestamp(),

            "learning_record_id":
                learning_record.get(
                    "learning_record_id"
                ),

            "document_id":
                learning_record.get(
                    "document_id"
                ),

            "filename":
                learning_record.get(
                    "filename"
                ),

            "previous_knowledge_state":
                learning_record.get(
                    "knowledge_state"
                ),

            "knowledge_state":
                knowledge_state,

            "verification_reason":
                reason,

            "knowledge_gap_count":
                len(
                    knowledge_gaps
                ),

            "evidence_count":
                len(
                    evidence_items
                ),

            "verified_evidence_count":
                self._count_verified_evidence(
                    evidence_items
                ),

            "contradiction_count":
                len(
                    contradictions
                ),

            "contradictions":
                contradictions,

            "provenance":
                provenance,

            "status":
                "completed"

        }


        self._append_log(
            verification_record
        )


        self.total_verifications += 1


        if knowledge_state == "verified":

            self.total_verified += 1

        elif knowledge_state == "contradicted":

            self.total_contradicted += 1

        elif knowledge_state == "ambiguous":

            self.total_ambiguous += 1

        else:

            self.total_insufficient_evidence += 1


        self.last_record = (
            verification_record
        )


        return verification_record


    def statistics(self):

        return {

            "total_verifications":
                self.total_verifications,

            "total_verified":
                self.total_verified,

            "total_contradicted":
                self.total_contradicted,

            "total_ambiguous":
                self.total_ambiguous,

            "total_insufficient_evidence":
                self.total_insufficient_evidence,

            "last_record":
                self.last_record

        }

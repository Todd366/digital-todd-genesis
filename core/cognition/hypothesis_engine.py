from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4
from core.paths import dt_path


def utc_now():
    return datetime.now(
        timezone.utc
    ).isoformat()


class HypothesisEngine:

    """
    Persistent hypothesis management engine.

    The engine maintains a stable hypothesis schema:

        id
        statement
        status
        confidence
        evidence_ids
        created_at
        revision

    Legacy records are normalized automatically when loaded.
    This prevents older JSONL records from breaking newer
    research cycles.
    """

    def __init__(
        self,
        storage_path=dt_path("data/hypotheses/hypotheses.jsonl")
    ):

        self.storage_path = Path(
            storage_path
        )

        self.storage_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )
        self.read_errors = []
        self.write_blocked = False


    # ========================================================
    # SCHEMA NORMALIZATION
    # ========================================================

    def _normalize(
        self,
        hypothesis
    ):
        """
        Normalize a hypothesis record into the
        current canonical schema.

        Legacy records may be missing fields.
        Missing IDs are generated automatically.
        """

        if not isinstance(
            hypothesis,
            dict
        ):
            return None


        # ----------------------------------------------------
        # ID
        # ----------------------------------------------------

        if not hypothesis.get(
            "id"
        ):

            hypothesis[
                "id"
            ] = str(
                uuid4()
            )


        # ----------------------------------------------------
        # STATEMENT
        # ----------------------------------------------------

        if not hypothesis.get(
            "statement"
        ):

            hypothesis[
                "statement"
            ] = hypothesis.get(
                "content",
                ""
            )


        # ----------------------------------------------------
        # STATUS
        # ----------------------------------------------------

        if not hypothesis.get(
            "status"
        ):

            hypothesis[
                "status"
            ] = "unverified"


        # ----------------------------------------------------
        # CONFIDENCE
        # ----------------------------------------------------

        confidence = hypothesis.get(
            "confidence"
        )

        if confidence is None:

            hypothesis[
                "confidence"
            ] = 0.30

        else:

            try:

                hypothesis[
                    "confidence"
                ] = max(
                    0.0,
                    min(
                        1.0,
                        float(
                            confidence
                        )
                    )
                )

            except (
                TypeError,
                ValueError
            ):

                hypothesis[
                    "confidence"
                ] = 0.30


        # ----------------------------------------------------
        # EVIDENCE
        # ----------------------------------------------------

        evidence_ids = hypothesis.get(
            "evidence_ids"
        )

        if not isinstance(
            evidence_ids,
            list
        ):

            hypothesis[
                "evidence_ids"
            ] = []


        # ----------------------------------------------------
        # CREATED AT
        # ----------------------------------------------------

        if not hypothesis.get(
            "created_at"
        ):

            hypothesis[
                "created_at"
            ] = utc_now()


        # ----------------------------------------------------
        # REVISION
        # ----------------------------------------------------

        revision = hypothesis.get(
            "revision"
        )

        if not isinstance(
            revision,
            int
        ):

            hypothesis[
                "revision"
            ] = 0


        return hypothesis


    # ========================================================
    # CREATE
    # ========================================================

    def create(
        self,
        statement,
        evidence_ids=None,
        confidence=0.30
    ):

        hypothesis = {

            "id":
                str(
                    uuid4()
                ),

            "statement":
                statement,

            "status":
                "unverified",

            "confidence":
                max(
                    0.0,
                    min(
                        1.0,
                        float(
                            confidence
                        )
                    )
                ),

            "evidence_ids":
                evidence_ids or [],

            "created_at":
                utc_now(),

            "revision":
                0

        }

        self._save(
            hypothesis
        )

        return hypothesis


    # ========================================================
    # GET
    # ========================================================

    def get(
        self,
        hypothesis_id
    ):

        for hypothesis in self.all():

            if (
                hypothesis.get(
                    "id"
                )
                == hypothesis_id
            ):

                return hypothesis

        return None


    # ========================================================
    # FIND SIMILAR
    # ========================================================

    def find_similar(
        self,
        statement
    ):

        """
        Find an existing hypothesis with
        equivalent semantic meaning.

        Current implementation uses normalized
        statement matching.

        Legacy records are normalized by all().
        """

        normalized = (
            statement
            .strip()
            .lower()
        )

        for hypothesis in self.all():

            existing = (
                hypothesis.get(
                    "statement",
                    ""
                )
                .strip()
                .lower()
            )

            if existing == normalized:

                return hypothesis

        return None


    # ========================================================
    # REINFORCE
    # ========================================================

    def reinforce(
        self,
        hypothesis_id,
        evidence_strength=0.05,
        reason="new supporting evidence"
    ):

        """
        Increase confidence in a hypothesis
        after additional supporting evidence.

        Confidence remains bounded between
        0.0 and 1.0.
        """

        hypothesis = self.get(
            hypothesis_id
        )

        if hypothesis is None:

            return None


        updated = min(
            1.0,
            hypothesis.get(
                "confidence",
                0.30
            )
            + evidence_strength
        )


        self.update_confidence(
            hypothesis_id,
            updated,
            reason
        )


        return self.get(
            hypothesis_id
        )


    # ========================================================
    # UPDATE CONFIDENCE
    # ========================================================

    def update_confidence(
        self,
        hypothesis_id,
        confidence,
        reason
    ):

        hypotheses = self.all()
        if self.write_blocked:
            raise RuntimeError(
                "Hypothesis updates are blocked because existing records "
                "could not be read safely. Original data was preserved."
            )

        updated = False


        for hypothesis in hypotheses:

            if (
                hypothesis.get(
                    "id"
                )
                == hypothesis_id
            ):

                hypothesis[
                    "confidence"
                ] = max(
                    0.0,
                    min(
                        1.0,
                        float(
                            confidence
                        )
                    )
                )

                hypothesis[
                    "revision"
                ] = (
                    hypothesis.get(
                        "revision",
                        0
                    )
                    + 1
                )

                hypothesis[
                    "last_update_reason"
                ] = reason

                hypothesis[
                    "updated_at"
                ] = utc_now()

                updated = True


        if not updated:

            return None


        self.storage_path.unlink(
            missing_ok=True
        )


        for hypothesis in hypotheses:

            self._save(
                hypothesis
            )


        return self.get(
            hypothesis_id
        )


    # ========================================================
    # MERGE DUPLICATES
    # ========================================================

    def merge_duplicates(
        self
    ):

        """
        Consolidate hypotheses with identical
        normalized statements.

        Keeps the strongest hypothesis and
        merges evidence history.

        Legacy records are normalized before
        duplicate processing.
        """

        hypotheses = self.all()
        if self.write_blocked:
            raise RuntimeError(
                "Hypothesis merging is blocked because existing records "
                "could not be read safely. Original data was preserved."
            )

        groups = {}


        for hypothesis in hypotheses:

            key = (
                hypothesis.get(
                    "statement",
                    ""
                )
                .strip()
                .lower()
            )

            groups.setdefault(
                key,
                []
            ).append(
                hypothesis
            )


        merged = []


        for group in groups.values():

            canonical = max(

                group,

                key=lambda h: (

                    h.get(
                        "confidence",
                        0.0
                    ),

                    h.get(
                        "revision",
                        0
                    )

                )

            )


            evidence = []


            for item in group:

                evidence.extend(

                    item.get(
                        "evidence_ids",
                        []
                    )

                )


            canonical[
                "evidence_ids"
            ] = list(

                dict.fromkeys(
                    evidence
                )

            )


            canonical[
                "merged_duplicates"
            ] = [

                item.get(
                    "id"
                )

                for item in group

                if item.get(
                    "id"
                )
                != canonical.get(
                    "id"
                )

            ]


            canonical[
                "revision"
            ] = (

                canonical.get(
                    "revision",
                    0
                )

                + len(
                    group
                )

                - 1

            )


            merged.append(
                canonical
            )


        self.storage_path.unlink(
            missing_ok=True
        )


        for hypothesis in merged:

            self._save(
                hypothesis
            )


        return merged


    # ========================================================
    # LOAD ALL
    # ========================================================

    def all(self):
        self.read_errors = []
        self.write_blocked = False

        if not self.storage_path.exists():
            return []

        results = []
        needs_migration = False

        with self.storage_path.open("rb") as file:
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
                    raw = json.loads(line)
                except json.JSONDecodeError as exc:
                    self.read_errors.append({
                        "line": line_number,
                        "error": str(exc),
                    })
                    continue

                if not isinstance(raw, dict):
                    self.read_errors.append({
                        "line": line_number,
                        "error": "record must be a JSON object",
                    })
                    continue

                normalized = self._normalize(raw)
                if normalized is None:
                    self.read_errors.append({
                        "line": line_number,
                        "error": "record could not be normalized",
                    })
                    continue

                if (
                    "id" not in raw
                    or "revision" not in raw
                    or "status" not in raw
                    or "evidence_ids" not in raw
                ):
                    needs_migration = True

                results.append(normalized)

        if self.read_errors:
            self.write_blocked = True
        elif needs_migration:
            self._rewrite_all(results)

        return results


    def _rewrite_all(
        self,
        hypotheses
    ):
        if self.write_blocked:
            raise RuntimeError(
                "Hypothesis rewrites are blocked because existing records "
                "could not be read safely. Original data was preserved."
            )

        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=str(self.storage_path.parent),
                prefix=f".{self.storage_path.name}.",
                suffix=".tmp",
                delete=False,
            ) as file:
                temporary_path = Path(file.name)
                for hypothesis in hypotheses:
                    normalized = self._normalize(hypothesis)
                    if normalized is not None:
                        file.write(
                            json.dumps(normalized, ensure_ascii=False) + "\n"
                        )
                file.flush()
                os.fsync(file.fileno())

            temporary_path.replace(self.storage_path)
            temporary_path = None
        finally:
            if temporary_path is not None:
                try:
                    temporary_path.unlink()
                except FileNotFoundError:
                    pass


    # ========================================================
    # SAVE
    # ========================================================

    def _save(
        self,
        hypothesis
    ):

        normalized = self._normalize(
            hypothesis
        )


        if normalized is None:

            return


        with self.storage_path.open(
            "a",
            encoding="utf-8"
        ) as f:

            f.write(

                json.dumps(
                    normalized,
                    ensure_ascii=False
                )

                + "\n"

            )

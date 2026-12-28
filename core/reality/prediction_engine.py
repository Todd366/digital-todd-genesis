from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from core.paths import dt_path


def utc_now():
    return datetime.now(
        timezone.utc
    ).isoformat()


class PredictionEngine:

    """
    Persistent prediction storage and lifecycle engine.

    Prediction lifecycle:

        pending
           |
           +---- confirmed
           |
           +---- contradicted
           |
           +---- partially_confirmed
           |
           +---- inconclusive -> pending

    Resolution metadata is persisted with the prediction
    so that the complete epistemic history survives process
    restarts.
    """

    VALID_OUTCOMES = {
        "confirmed",
        "contradicted",
        "partially_confirmed",
        "inconclusive",
    }


    def __init__(
        self,
        storage_path=dt_path("data/predictions/predictions.jsonl")
    ):

        self.storage_path = Path(
            storage_path
        )

        self.storage_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )
        self.read_errors = []


    # ========================================================
    # CREATE
    # ========================================================

    def create(
        self,
        hypothesis_id,
        prediction,
        confidence
    ):

        record = {

            "id":
                str(
                    uuid4()
                ),

            "hypothesis_id":
                hypothesis_id,

            "prediction":
                prediction,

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

            "status":
                "pending",

            "created_at":
                utc_now()

        }


        self._append(
            record
        )


        return record


    # ========================================================
    # GET
    # ========================================================

    def get(
        self,
        prediction_id
    ):

        for prediction in self.all():

            if (
                prediction.get(
                    "id"
                )
                == prediction_id
            ):

                return prediction


        return None


    # ========================================================
    # UPDATE
    # ========================================================

    def update(
        self,
        prediction_id,
        **updates
    ):

        predictions = self.all()
        if self.read_errors:
            raise RuntimeError(
                "Prediction updates are blocked because existing records "
                "could not be read safely. Original data was preserved."
            )

        updated_prediction = None


        for prediction in predictions:

            if (
                prediction.get(
                    "id"
                )
                == prediction_id
            ):

                prediction.update(
                    updates
                )

                updated_prediction = (
                    prediction
                )

                break


        if updated_prediction is None:

            return None


        self._rewrite(
            predictions
        )


        return updated_prediction


    # ========================================================
    # RESOLVE
    # ========================================================

    def resolve(
        self,
        prediction_id,
        outcome,
        resolution_notes=None,
        confidence_delta=0.10,
        **metadata
    ):

        prediction = self.get(
            prediction_id
        )


        if prediction is None:

            return None


        # ----------------------------------------------------
        # Validate outcome
        # ----------------------------------------------------

        if outcome not in self.VALID_OUTCOMES:

            raise ValueError(

                "Unsupported prediction outcome: "

                + str(
                    outcome
                )

            )


        # ----------------------------------------------------
        # Prevent double resolution
        # ----------------------------------------------------

        current_status = str(
            prediction.get(
                "status",
                "pending"
            )
        ).lower()


        if current_status in (
            "confirmed",
            "contradicted",
            "partially_confirmed",
        ):

            return prediction


        # ----------------------------------------------------
        # Current confidence
        # ----------------------------------------------------

        confidence = float(
            prediction.get(
                "confidence",
                0.0
            )
        )


        status = current_status


        # ----------------------------------------------------
        # Apply outcome
        # ----------------------------------------------------

        if outcome == "confirmed":

            confidence = min(

                1.0,

                confidence
                + confidence_delta

            )

            status = "confirmed"


        elif outcome == "partially_confirmed":

            confidence = min(

                1.0,

                confidence
                + (
                    confidence_delta
                    / 2
                )

            )

            status = (
                "partially_confirmed"
            )


        elif outcome == "contradicted":

            confidence = max(

                0.0,

                confidence
                - confidence_delta

            )

            status = "contradicted"


        elif outcome == "inconclusive":

            # No confidence change.
            # Prediction remains pending.

            status = "pending"


        # ----------------------------------------------------
        # Base resolution fields
        # ----------------------------------------------------

        updates = {

            "confidence":
                confidence,

            "status":
                status,

            "outcome":
                outcome,

            "resolution_notes":
                resolution_notes,

            "resolved_at":
                utc_now()

        }


        # ----------------------------------------------------
        # Persist audit metadata
        # ----------------------------------------------------

        updates.update(
            metadata
        )


        return self.update(

            prediction_id,

            **updates

        )


    # ========================================================
    # ALL
    # ========================================================

    def all(
        self
    ):
        self.read_errors = []

        if not self.storage_path.exists():
            return []

        results = []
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
                    record = json.loads(line)
                    if not isinstance(record, dict):
                        raise ValueError("record must be a JSON object")
                    results.append(record)
                except (json.JSONDecodeError, ValueError) as exc:
                    self.read_errors.append({
                        "line": line_number,
                        "error": str(exc),
                    })

        return results


    # ========================================================
    # INTERNAL APPEND
    # ========================================================

    def _append(self, record):
        with self.storage_path.open("a", encoding="utf-8") as file:
            file.write(
                json.dumps(record, ensure_ascii=False) + "\n"
            )

    # ========================================================
    # INTERNAL REWRITE
    # ========================================================

    def _rewrite(
        self,
        predictions
    ):
        if self.read_errors:
            raise RuntimeError(
                "Prediction rewrites are blocked because existing records "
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
                for prediction in predictions:
                    file.write(
                        json.dumps(prediction, ensure_ascii=False) + "\n"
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

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional
from core.paths import dt_path


def utc_now():
    return datetime.now(
        timezone.utc
    ).isoformat()


class PredictionLedger:

    """
    Persistent ledger for prediction outcomes.

    Important epistemic rule:

    A prediction is not considered successful,
    failed, or calibrated until it has a resolved
    outcome.

    Unresolved predictions are tracked separately
    and excluded from accuracy calculations.
    """

    def __init__(
        self,
        storage_path=dt_path("data/predictions/ledger.jsonl")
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
    # RECORD
    # ========================================================

    def record(
        self,
        prediction,
        outcome
    ):

        confidence_before = float(
            prediction.get(
                "confidence",
                0.0
            )
        )

        confidence_after = prediction.get(
            "confidence_after",
            confidence_before
        )

        entry = {

            "prediction_id":
                prediction["id"],

            "hypothesis_id":
                prediction["hypothesis_id"],

            "confidence_before":
                confidence_before,

            "outcome":
                outcome,

            "confidence_after":
                confidence_after,

            "resolved":
                outcome
                in (
                    "confirmed",
                    "contradicted"
                ),

            "error":
                self._calculate_error(
                    confidence_before,
                    outcome
                ),

            "timestamp":
                utc_now()

        }


        with self.storage_path.open(
            "a",
            encoding="utf-8"
        ) as f:

            f.write(
                json.dumps(
                    entry,
                    ensure_ascii=False
                )
                + "\n"
            )


        return entry


    # ========================================================
    # ERROR
    # ========================================================

    def _calculate_error(
        self,
        confidence,
        outcome
    ):

        if outcome == "confirmed":

            return round(
                1.0 - confidence,
                4
            )


        if outcome == "contradicted":

            return round(
                0.0 - confidence,
                4
            )


        # Unresolved predictions have no
        # measurable prediction error yet.

        return None


    # ========================================================
    # CALIBRATION
    # ========================================================

    def calibration(
        self
    ):

        entries = self.all()

        if not entries:

            return {

                "total_predictions":
                    0,

                "resolved_predictions":
                    0,

                "pending_predictions":
                    0,

                "confirmed_predictions":
                    0,

                "contradicted_predictions":
                    0,

                "average_confidence":
                    0.0,

                "success_rate":
                    None,

                "calibration_gap":
                    None,

                "read_errors":
                    list(self.read_errors)

            }


        resolved = [

            item

            for item in entries

            if item.get(
                "outcome"
            )
            in (
                "confirmed",
                "contradicted"
            )

        ]


        pending = [

            item

            for item in entries

            if item.get(
                "outcome"
            )
            not in (
                "confirmed",
                "contradicted"
            )

        ]


        confirmed = sum(

            1

            for item in resolved

            if item.get(
                "outcome"
            )
            == "confirmed"

        )


        contradicted = sum(

            1

            for item in resolved

            if item.get(
                "outcome"
            )
            == "contradicted"

        )


        if resolved:

            average_confidence = (

                sum(

                    float(
                        item.get(
                            "confidence_before",
                            0.0
                        )
                    )

                    for item in resolved

                )

                /

                len(
                    resolved
                )

            )


            success_rate = (

                confirmed

                /

                len(
                    resolved
                )

            )


            calibration_gap = (

                average_confidence

                -

                success_rate

            )

        else:

            average_confidence = 0.0

            success_rate = None

            calibration_gap = None


        return {

            "total_predictions":
                len(
                    entries
                ),

            "resolved_predictions":
                len(
                    resolved
                ),

            "pending_predictions":
                len(
                    pending
                ),

            "confirmed_predictions":
                confirmed,

            "contradicted_predictions":
                contradicted,

            "average_confidence":
                round(
                    average_confidence,
                    4
                ),

            "success_rate":
                (
                    round(
                        success_rate,
                        4
                    )
                    if success_rate is not None
                    else None
                ),

            "calibration_gap":
                (
                    round(
                        calibration_gap,
                        4
                    )
                    if calibration_gap is not None
                    else None
                ),

            "read_errors":
                list(self.read_errors)

        }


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
    # ACCURACY
    # ========================================================

    def accuracy(
        self
    ):

        calibration = (
            self.calibration()
        )


        success_rate = (
            calibration[
                "success_rate"
            ]
        )


        if success_rate is None:

            return None


        return success_rate

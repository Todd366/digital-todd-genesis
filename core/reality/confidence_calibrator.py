from dataclasses import dataclass


@dataclass
class ConfidenceAdjustment:

    current_confidence: float
    adjusted_confidence: float
    calibration_gap: float
    reason: str



class ConfidenceCalibrator:

    def __init__(
        self,
        ledger,
        learning_rate=0.5
    ):

        self.ledger = ledger
        self.learning_rate = learning_rate


    def adjust(
        self,
        confidence
    ):

        metrics = self.ledger.calibration()

        gap = metrics[
            "calibration_gap"
        ]

        adjustment = (
            gap
            * self.learning_rate
        )


        adjusted = max(
            0.0,
            min(
                1.0,
                confidence
                - adjustment
            )
        )


        if gap > 0:

            reason = (
                "confidence reduced due "
                "to historical overconfidence"
            )

        elif gap < 0:

            reason = (
                "confidence increased due "
                "to historical underconfidence"
            )

        else:

            reason = (
                "no calibration adjustment"
            )


        return ConfidenceAdjustment(
            current_confidence=confidence,
            adjusted_confidence=round(
                adjusted,
                4
            ),
            calibration_gap=round(
                gap,
                4
            ),
            reason=reason
        )

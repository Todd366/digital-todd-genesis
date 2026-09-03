from datetime import datetime, timezone


class BSTMReasoning:


    def analyse(
        self,
        symbol,
        modules
    ):

        confidence = 0

        bias_score = 0


        for item in modules:

            confidence += item.get(
                "confidence",
                0
            )

            bias_score += item.get(
                "bias",
                0
            )


        if modules:

            confidence = (
                confidence /
                len(modules)
            )


        direction = "neutral"


        if bias_score > 0:
            direction = "bullish"

        elif bias_score < 0:
            direction = "bearish"


        return {

            "symbol":
                symbol,

            "direction":
                direction,

            "confidence":
                round(
                    confidence,
                    2
                ),

            "evidence":
                modules,

            "timestamp":
                datetime.now(
                    timezone.utc
                ).isoformat()

        }

class TradeDecision:


    def decide(
        self,
        analysis,
        validation,
        risk
    ):

        direction = analysis.get(
            "direction",
            "neutral"
        )

        confidence = analysis.get(
            "confidence",
            0
        )

        status = validation.get(
            "status",
            "rejected"
        )


        action = "WAIT"


        if (
            status == "validated"
            and confidence >= 60
        ):

            if direction == "bullish":

                action = "BUY"


            elif direction == "bearish":

                action = "SELL"


        return {

            "action":
                action,

            "direction":
                direction,

            "confidence":
                confidence,

            "risk":
                risk,

            "reason":

                "validated BSTM-X signal"
                if action != "WAIT"
                else
                "conditions not satisfied"

        }

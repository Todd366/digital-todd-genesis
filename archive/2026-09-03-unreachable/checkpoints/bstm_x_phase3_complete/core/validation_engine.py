class ValidationEngine:


    def validate(
        self,
        decision,
        minimum_confidence=50
    ):

        confidence = decision.get(
            "confidence",
            0
        )


        direction = decision.get(
            "direction",
            "neutral"
        )


        if confidence < minimum_confidence:

            return {

                "status":
                    "rejected",

                "reason":
                    "insufficient confidence",

                "decision":
                    decision

            }


        if direction == "neutral":

            return {

                "status":
                    "wait",

                "reason":
                    "no directional agreement",

                "decision":
                    decision

            }


        return {

            "status":
                "validated",

            "reason":
                "confidence threshold reached",

            "decision":
                decision

        }

class ExplanationEngine:


    def explain(
        self,
        decision,
        reasoning
    ):

        return {

            "decision":
                decision,

            "reasoning":
                reasoning,

            "explanation":
                (
                    "Decision generated from "
                    "observations, knowledge, "
                    "capabilities and previous learning."
                )

        }

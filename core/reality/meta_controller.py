class MetaController:

    def __init__(
        self,
        health_history
    ):

        self.health_history = (
            health_history
        )


    def analyse(self):

        history = (
            self.health_history.history()
        )


        if not history:

            return {

                "priority":
                    "collect_data",

                "reason":
                    "no health history available"

            }


        latest = history[-1]["health"]


        priorities = []


        if (
            latest["prediction_success_rate"]
            < 0.8
        ):

            priorities.append(
                (
                    "prediction_accuracy",
                    "prediction outcomes require improvement"
                )
            )


        if (
            abs(
                latest["calibration_gap"]
            )
            > 0.2
        ):

            priorities.append(
                (
                    "confidence_calibration",
                    "confidence model requires adjustment"
                )
            )


        if (
            latest["evolution_events"]
            == 0
        ):

            priorities.append(
                (
                    "hypothesis_evolution",
                    "hypotheses are not adapting"
                )
            )


        if not priorities:

            priorities.append(
                (
                    "knowledge_expansion",
                    "system is stable; gather more evidence"
                )
            )


        priority, reason = priorities[0]


        return {

            "priority":
                priority,

            "reason":
                reason,

            "observed_health":
                latest

        }

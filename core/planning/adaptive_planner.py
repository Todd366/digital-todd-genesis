from datetime import datetime, timezone


class AdaptivePlanner:

    def __init__(
        self,
        meta_controller
    ):

        self.meta_controller = (
            meta_controller
        )


    def create_plan(self):

        priority = (
            self.meta_controller.analyse()
        )


        return {

            "created":
                datetime.now(
                    timezone.utc
                ).isoformat(),

            "objective":
                priority["priority"],

            "reason":
                priority["reason"],

            "action":
                self._action(
                    priority["priority"]
                )

        }


    def _action(
        self,
        priority
    ):

        actions = {

            "confidence_calibration":
                "collect additional prediction outcomes",

            "prediction_accuracy":
                "generate more measurable predictions",

            "hypothesis_evolution":
                "review stagnant hypotheses",

            "knowledge_expansion":
                "collect new observations"

        }


        return actions.get(
            priority,
            "continue research cycle"
        )

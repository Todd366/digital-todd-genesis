class PlannerAgent:


    def plan(
        self,
        objective
    ):

        return {

            "agent":
                "planner",

            "objective":
                objective,

            "steps":
                [
                    "analyse",
                    "execute",
                    "evaluate"
                ]

        }

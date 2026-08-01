class CycleManager:


    def __init__(
        self,
        todd
    ):

        self.todd = todd



    def run_cycle(
        self,
        objective
    ):

        thought = self.todd.deliberate(
            objective
        )


        plan = self.todd.plan(
            objective
        )


        return {

            "objective":
                objective,

            "deliberation":
                thought,

            "plan":
                plan

        }

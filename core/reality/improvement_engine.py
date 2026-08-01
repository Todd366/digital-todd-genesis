class ImprovementEngine:

    def analyse(
        self,
        health,
        plan
    ):

        return {

            "current_state":
                health,

            "target":
                plan["objective"],

            "recommended_action":
                plan["action"],

            "status":
                "ready"

        }

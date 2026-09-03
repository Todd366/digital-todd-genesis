class MotivationEngine:


    def score(
        self,
        goal
    ):

        importance = 0


        if goal.get(
            "priority"
        ) == "high":

            importance = 100


        return {

            "goal":
                goal,

            "motivation":
                importance

        }

class GoalGenerator:


    def generate(
        self,
        curiosity
    ):

        goals = []


        for item in curiosity:

            goals.append(

                {
                    "goal":
                        item,

                    "source":
                        "self_generated",

                    "priority":
                        "high"

                }

            )


        return goals

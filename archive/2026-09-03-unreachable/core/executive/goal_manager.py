class GoalManager:


    def __init__(self):

        self.goals = []



    def create(
        self,
        goal
    ):

        self.goals.append(
            {
                "goal": goal,
                "status": "active"
            }
        )


    def list(
        self
    ):

        return self.goals

class PriorityEngine:


    def __init__(self):

        self.priorities = []



    def add(
        self,
        priority
    ):

        self.priorities.append(
            priority
        )



    def get(self):

        return self.priorities

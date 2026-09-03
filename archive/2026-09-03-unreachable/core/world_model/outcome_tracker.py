class OutcomeTracker:


    def __init__(self):

        self.results = []



    def record(
        self,
        prediction,
        outcome
    ):

        self.results.append(

            {
                "prediction":
                    prediction,

                "outcome":
                    outcome

            }

        )


        return self.results

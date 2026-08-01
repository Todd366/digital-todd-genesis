class ErrorDetector:


    def compare(
        self,
        prediction,
        outcome
    ):

        error = {

            "prediction":
                prediction,

            "outcome":
                outcome,

            "matched":
                prediction == outcome

        }


        return error

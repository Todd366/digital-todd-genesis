class PredictionEngine:


    def predict(
        self,
        observation
    ):

        return {

            "input":
                observation,

            "prediction":
                "awaiting outcome",

            "confidence":
                50

        }

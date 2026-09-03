class BSTMScoring:


    def __init__(self):

        self.timeframe_weights = {

            "D1": 5,
            "H4": 3,
            "H1": 2,
            "M15": 1,
            "M1": 0.5

        }


    def score(
        self,
        timeframe_results
    ):

        total = 0
        weighted_bias = 0

        module_count = 0
        bullish = 0
        bearish = 0


        for tf, modules in timeframe_results.items():

            weight = self.timeframe_weights.get(
                tf,
                1
            )


            for name, result in modules.items():

                bias = result.get(
                    "bias",
                    0
                )

                confidence = result.get(
                    "confidence",
                    0
                )


                if bias > 0:
                    bullish += 1

                elif bias < 0:
                    bearish += 1


                weighted_bias += (
                    bias *
                    confidence *
                    weight
                )


                total += (
                    confidence *
                    weight
                )


                module_count += 1


        bias_score = 0

        if total:

            bias_score = (
                weighted_bias /
                total
            )


        agreement = 0

        if module_count:

            agreement = (
                max(
                    bullish,
                    bearish
                )
                /
                module_count
            )


        confidence = round(
            agreement * 100,
            2
        )


        direction = "neutral"


        if bias_score > 0.15:

            direction = "bullish"


        elif bias_score < -0.15:

            direction = "bearish"


        return {

            "direction":
                direction,

            "bias_score":
                round(
                    bias_score,
                    3
                ),

            "agreement":
                round(
                    agreement,
                    3
                ),

            "confidence":
                confidence,

            "modules_checked":
                module_count

        }

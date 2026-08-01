class ConfidenceFusion:


    def __init__(self):

        self.weights = {

            "D1": 5,
            "H4": 3,
            "H1": 2,
            "M15": 1,
            "M1": 0.5

        }


    def calculate(
        self,
        timeframe_results
    ):

        total_weight = 0
        weighted_bias = 0
        confidence_sum = 0
        count = 0


        for tf, modules in timeframe_results.items():

            tf_weight = self.weights.get(
                tf,
                1
            )


            for name, result in modules.items():

                if "bias" not in result:
                    continue


                bias = result.get(
                    "bias",
                    0
                )

                confidence = result.get(
                    "confidence",
                    0
                )


                weighted_bias += (
                    bias *
                    confidence *
                    tf_weight
                )


                total_weight += (
                    confidence *
                    tf_weight
                )


                confidence_sum += confidence

                count += 1


        direction = "neutral"

        score = 0


        if total_weight:

            score = (
                weighted_bias /
                total_weight
            )


        if score > 0.15:

            direction = "bullish"


        elif score < -0.15:

            direction = "bearish"


        average_confidence = (
            confidence_sum / count
            if count
            else 0
        )


        return {

            "direction":
                direction,

            "bias_score":
                round(score,3),

            "confidence":
                round(
                    average_confidence,
                    2
                )

        }

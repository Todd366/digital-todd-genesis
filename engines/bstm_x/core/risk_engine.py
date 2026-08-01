class RiskEngine:


    def calculate(
        self,
        price,
        direction,
        volatility=1
    ):

        distance = (
            price *
            0.01 *
            volatility
        )


        if direction == "bullish":

            return {

                "entry":
                    price,

                "stop_loss":
                    round(
                        price-distance,
                        2
                    ),

                "target_1":
                    round(
                        price+(distance*2),
                        2
                    ),

                "target_2":
                    round(
                        price+(distance*3),
                        2
                    ),

                "risk_reward":
                    3

            }


        if direction == "bearish":

            return {

                "entry":
                    price,

                "stop_loss":
                    round(
                        price+distance,
                        2
                    ),

                "target_1":
                    round(
                        price-(distance*2),
                        2
                    ),

                "target_2":
                    round(
                        price-(distance*3),
                        2
                    ),

                "risk_reward":
                    3

            }


        return {

            "entry":
                price,

            "stop_loss":
                price,

            "target_1":
                price,

            "target_2":
                price,

            "risk_reward":
                0

        }

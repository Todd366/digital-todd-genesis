class RiskEngine:


    def calculate(
        self,
        price,
        direction
    ):

        distance = price * 0.01


        if direction == "bullish":

            return {

                "entry":
                    price,

                "stop_loss":
                    price - distance,

                "target":
                    price + distance * 3

            }


        if direction == "bearish":

            return {

                "entry":
                    price,

                "stop_loss":
                    price + distance,

                "target":
                    price - distance * 3

            }


        return {

            "entry":
                price,

            "stop_loss":
                None,

            "target":
                None

        }

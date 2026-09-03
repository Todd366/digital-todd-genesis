class Metrics:


    def calculate(
        self,
        trades
    ):

        wins = 0
        losses = 0


        for trade in trades:

            if trade.get(
                "profit",
                0
            ) > 0:

                wins += 1

            else:

                losses += 1


        total = (
            wins +
            losses
        )


        return {

            "trades":
                total,

            "wins":
                wins,

            "losses":
                losses,

            "win_rate":

                round(
                    wins / total * 100,
                    2
                )
                if total
                else 0

        }

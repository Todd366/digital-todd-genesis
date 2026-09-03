class PerformanceReport:


    def generate(
        self,
        portfolio,
        trades
    ):

        wins = [
            t for t in trades
            if t.profit > 0
        ]


        losses = [
            t for t in trades
            if t.profit <= 0
        ]


        total = len(
            trades
        )


        return {

            "trades":
                total,

            "wins":
                len(wins),

            "losses":
                len(losses),

            "win_rate":

                round(
                    len(wins) /
                    total *
                    100,
                    2
                )
                if total
                else 0,

            "account":
                portfolio.stats()

        }

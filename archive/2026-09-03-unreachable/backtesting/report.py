class BacktestReport:


    def generate(
        self,
        trades
    ):

        total = len(
            trades
        )

        profit = sum(
            t.profit
            for t in trades
        )


        wins = len(
            [
                t for t in trades
                if t.profit > 0
            ]
        )


        return {

            "trades":
                total,

            "profit":
                round(
                    profit,
                    2
                ),

            "win_rate":

                round(
                    wins / total * 100,
                    2
                )
                if total
                else 0

        }

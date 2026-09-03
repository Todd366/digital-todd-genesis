class PortfolioManager:


    def __init__(
        self,
        balance=10000
    ):

        self.start_balance = balance

        self.balance = balance

        self.equity_curve = []



    def apply_trade(
        self,
        trade
    ):

        self.balance += (
            trade.profit
        )


        self.equity_curve.append(
            self.balance
        )



    def stats(self):

        return {

            "starting_balance":
                self.start_balance,

            "ending_balance":
                round(
                    self.balance,
                    2
                ),

            "return":
                round(
                    self.balance -
                    self.start_balance,
                    2
                )

        }

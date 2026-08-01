class Portfolio:


    def __init__(
        self,
        balance=10000
    ):

        self.balance = balance

        self.positions = []

        self.history = []


    def open_trade(
        self,
        trade
    ):

        self.positions.append(
            trade
        )


    def close_trade(
        self,
        result
    ):

        self.history.append(
            result
        )


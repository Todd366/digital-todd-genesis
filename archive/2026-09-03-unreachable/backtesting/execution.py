from backtesting.trade import Trade


class ExecutionEngine:


    def __init__(self):

        self.active = None

        self.completed = []



    def execute(
        self,
        decision,
        risk
    ):

        action = decision.get(
            "action",
            "WAIT"
        )


        if action == "BUY":

            self.active = Trade(
                "BUY",
                risk["entry"],
                risk["stop_loss"],
                risk["target_2"]
            )


        elif action == "SELL":

            self.active = Trade(
                "SELL",
                risk["entry"],
                risk["stop_loss"],
                risk["target_2"]
            )


        return self.active



    def update(
        self,
        price
    ):

        if self.active:

            self.active.update(
                price
            )


            if self.active.status == "CLOSED":

                self.completed.append(
                    self.active
                )

                self.active = None



        return self.completed

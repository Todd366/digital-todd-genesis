class Trade:


    def __init__(
        self,
        direction,
        entry,
        stop,
        target
    ):

        self.direction = direction

        self.entry = entry

        self.stop = stop

        self.target = target

        self.status = "OPEN"

        self.exit = None

        self.profit = 0



    def update(
        self,
        price
    ):

        if self.direction == "BUY":

            if price <= self.stop:

                self.close(
                    self.stop
                )

            elif price >= self.target:

                self.close(
                    self.target
                )


        elif self.direction == "SELL":

            if price >= self.stop:

                self.close(
                    self.stop
                )

            elif price <= self.target:

                self.close(
                    self.target
                )



    def close(
        self,
        price
    ):

        self.exit = price

        self.status = "CLOSED"


        if self.direction == "BUY":

            self.profit = (
                self.exit -
                self.entry
            )

        else:

            self.profit = (
                self.entry -
                self.exit
            )

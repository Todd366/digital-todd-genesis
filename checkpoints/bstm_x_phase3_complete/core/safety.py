class SafetyEngine:


    def __init__(self):

        self.daily_loss_limit = 2


    def approve(
        self,
        account_loss
    ):

        if account_loss >= self.daily_loss_limit:

            return {

                "approved":
                    False,

                "reason":
                    "daily loss limit reached"

            }


        return {

            "approved":
                True,

            "reason":
                "risk limits acceptable"

        }

from datetime import datetime, timezone


class Heartbeat:


    def __init__(self):

        self.cycles = 0



    def pulse(
        self
    ):

        self.cycles += 1

        return {

            "cycle":
                self.cycles,

            "timestamp":
                datetime.now(
                    timezone.utc
                ).isoformat(),

            "status":
                "alive"

        }

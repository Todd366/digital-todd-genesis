from datetime import datetime, timezone


class DecisionObject:


    def build(
        self,
        symbol,
        analysis,
        risk,
        validation,
        human_signal=None
    ):

        return {

            "symbol":
                symbol,

            "timestamp":
                datetime.now(
                    timezone.utc
                ).isoformat(),

            "market":

                analysis,

            "risk":

                risk,

            "validation":

                validation,

            "human_signal":

                human_signal,

            "final_state":

                validation.get(
                    "status",
                    "unknown"
                )

        }

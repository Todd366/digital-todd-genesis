from datetime import datetime, timezone


class ObservationEngine:


    def observe(
        self,
        data
    ):

        return {

            "timestamp":
                datetime.now(
                    timezone.utc
                ).isoformat(),

            "observation":
                data

        }

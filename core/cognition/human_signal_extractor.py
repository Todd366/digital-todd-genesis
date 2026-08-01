import re
from datetime import datetime, timezone


class HumanSignalExtractor:


    def extract(
        self,
        message
    ):

        text = message.lower()

        signals = []


        # Market observations

        market_terms = [
            "bitcoin",
            "btc",
            "crypto",
            "stock",
            "market",
            "liquidity",
            "volume",
            "volatility",
            "trend"
        ]


        for term in market_terms:

            if term in text:

                signals.append(
                    {
                        "type":
                            "market_observation",

                        "signal":
                            term,

                        "context":
                            message
                    }
                )


        # Predictions

        prediction_terms = [
            "will",
            "expect",
            "think",
            "believe",
            "should",
            "likely"
        ]


        if any(
            word in text
            for word in prediction_terms
        ):

            signals.append(
                {
                    "type":
                        "human_prediction",

                    "content":
                        message
                }
            )


        # Risk signals

        risk_terms = [
            "risk",
            "danger",
            "uncertain",
            "avoid",
            "concern",
            "warning"
        ]


        if any(
            word in text
            for word in risk_terms
        ):

            signals.append(
                {
                    "type":
                        "risk_observation",

                    "content":
                        message
                }
            )


        return {

            "timestamp":
                datetime.now(
                    timezone.utc
                ).isoformat(),

            "original":
                message,

            "signals":
                signals,

            "signal_count":
                len(signals)

        }

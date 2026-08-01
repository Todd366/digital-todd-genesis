from datetime import datetime, timezone


class PriceProvider:


    def get_price(
        self,
        symbol
    ):

        # Temporary safe interface.
        # This will later connect to the original BSTM-X data layer.

        prices = {

            "GC=F":
                3300.0,

            "BTC":
                100000.0

        }


        return {

            "symbol":
                symbol,

            "price":
                prices.get(
                    symbol,
                    0
                ),

            "timestamp":
                datetime.now(
                    timezone.utc
                ).isoformat()

        }

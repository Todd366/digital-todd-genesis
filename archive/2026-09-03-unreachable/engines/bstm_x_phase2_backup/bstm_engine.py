from engines.bstm_x.core.reasoning import BSTMReasoning
from engines.bstm_x.core.risk_engine import RiskEngine
from engines.bstm_x.core.price_provider import PriceProvider


class BSTMEngine:


    def __init__(self):

        self.reasoning = BSTMReasoning()

        self.risk = RiskEngine()

        self.price_provider = PriceProvider()


    def analyse(
        self,
        symbol="GC=F"
    ):

        price_data = self.price_provider.get_price(
            symbol
        )

        modules = [

            {
                "name":
                    "structure",

                "bias":
                    1,

                "confidence":
                    75
            },

            {
                "name":
                    "liquidity",

                "bias":
                    1,

                "confidence":
                    70
            },

            {
                "name":
                    "order_flow",

                "bias":
                    0,

                "confidence":
                    50
            }

        ]


        result = self.reasoning.analyse(
            symbol,
            modules
        )


        result["price"] = (
            price_data["price"]
        )


        result["risk"] = (
            self.risk.calculate(
                price_data["price"],
                result["direction"]
            )
        )


        return result

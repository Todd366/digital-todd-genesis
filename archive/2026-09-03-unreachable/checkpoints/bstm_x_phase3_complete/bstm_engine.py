from engines.bstm_x.core.reasoning import BSTMReasoning
from engines.bstm_x.core.risk_engine import RiskEngine
from engines.bstm_x.core.price_provider import PriceProvider
from engines.bstm_x.core.real_analyser import RealBSTMAnalyser
from engines.bstm_x.core.timeframe_engine import TimeframeEngine
from engines.bstm_x.core.scoring import BSTMScoring
from engines.bstm_x.core.decision_object import DecisionObject
from engines.bstm_x.core.trade_decision import TradeDecision
from engines.bstm_x.core.confidence_fusion import ConfidenceFusion
from engines.bstm_x.core.validation_engine import ValidationEngine


class BSTMEngine:


    def __init__(self):

        self.reasoning = BSTMReasoning()

        self.risk = RiskEngine()

        self.price_provider = PriceProvider()

        self.analyser = RealBSTMAnalyser()

        self.timeframes = TimeframeEngine()

        self.scoring = BSTMScoring()

        self.decision_builder = DecisionObject()

        self.trade_decision = TradeDecision()

        self.fusion = ConfidenceFusion()

        self.validation = ValidationEngine()



    def analyse(
        self,
        symbol="GC=F",
        timeframe_data=None
    ):

        price_data = (
            self.price_provider.get_price(
                symbol
            )
        )


        if timeframe_data is None:

            timeframe_data = (
                self.timeframes.load()
            )


        module_results = {}


        for name, df in timeframe_data["timeframes"].items():

            module_results[name] = (
                self.analyser.analyse(
                    df
                )
            )


        return {

            "engine":
                "BSTM-X REAL",

            "symbol":
                symbol,

            "price":
                price_data["price"],

            "modules":
                module_results,

            "decision":
                self.fusion.calculate(
                    module_results
                ),

            "validation":
                self.validation.validate(
                    self.fusion.calculate(
                        module_results
                    )
                )

        }


from backtesting.execution import ExecutionEngine
from backtesting.portfolio_manager import PortfolioManager


class FullBacktest:


    def __init__(
        self,
        engine
    ):

        self.engine = engine

        self.execution = ExecutionEngine()

        self.portfolio = PortfolioManager()



    def run(
        self,
        timeframe_data
    ):

        results = []


        d1 = timeframe_data["D1"]


        for index in range(
            50,
            len(d1)
        ):


            sliced = {}


            for name, df in timeframe_data.items():

                sliced[name] = (
                    df.iloc[:index]
                )


            analysis = self.engine.analyse(
                "GC=F",
                {
                    "timeframes":
                        sliced,

                    "stale":
                        {}
                }
            )


            decision = analysis.get(
                "decision",
                {}
            )


            risk = analysis.get(
                "risk",
                {}
            )


            self.execution.execute(
                decision,
                risk
            )


            price = (
                d1["close"].iloc[index]
            )


            closed = self.execution.update(
                price
            )


            for trade in closed:

                self.portfolio.apply_trade(
                    trade
                )


            results.append(
                analysis
            )


        return results

class BacktestEngine:


    def __init__(
        self,
        bstm_engine,
        portfolio
    ):

        self.engine = bstm_engine

        self.portfolio = portfolio



    def run(
        self,
        candles
    ):

        results = []


        for candle in candles:


            analysis = self.engine.analyse()


            results.append(
                analysis
            )


        return results

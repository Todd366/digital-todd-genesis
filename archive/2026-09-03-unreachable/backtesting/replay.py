class HistoricalReplay:


    def __init__(
        self,
        engine
    ):

        self.engine = engine



    def run(
        self,
        timeframe_data
    ):

        results = []


        main_tf = (
            timeframe_data["D1"]
        )


        total = len(
            main_tf
        )


        for index in range(
            50,
            total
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


            results.append(

                {
                    "step":
                        index,

                    "analysis":
                        analysis

                }

            )


            if index % 10 == 0:

                print(
                    "Replay step:",
                    index,
                    "/",
                    total
                )


        return results

from engines.bstm_x.modules.real_modules import MODULES


class RealBSTMAnalyser:


    def analyse(
        self,
        timeframe_data
    ):

        results = {}


        for name, module in MODULES.items():

            try:

                results[name] = module(
                    timeframe_data
                )

            except Exception as e:

                results[name] = {

                    "error":
                        str(e)

                }


        return results

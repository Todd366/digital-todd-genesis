from engines.bstm_x.core.analysis_modules import MODULES


class RealBSTMAnalyser:

    def analyse(
        self,
        timeframe_data,
    ):
        results = {}

        for name, module in MODULES.items():
            try:
                results[name] = module(
                    timeframe_data
                )

            except Exception as exc:
                results[name] = {
                    "error": str(exc),
                }

        return results

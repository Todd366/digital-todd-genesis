from engines.bstm_x.migration_source.bstm_x import get_timeframes


class TimeframeEngine:


    def load(
        self
    ):

        timeframes, stale = get_timeframes()

        return {

            "timeframes":
                timeframes,

            "stale":
                stale

        }

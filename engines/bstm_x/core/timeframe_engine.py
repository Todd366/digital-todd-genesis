from __future__ import annotations

from engines.bstm_x.core.data_engine import MarketDataEngine


class TimeframeEngine:
    """
    Canonical timeframe orchestration layer.

    MarketDataEngine owns market-data retrieval and timeframe construction.
    TimeframeEngine provides the higher-level interface used by callers.
    """

    def __init__(
        self,
        data_engine: MarketDataEngine | None = None,
    ):
        self.data_engine = (
            data_engine
            or MarketDataEngine()
        )

    def load(
        self,
    ):
        timeframes, stale = (
            self.data_engine.get_timeframes()
        )

        return {
            "timeframes": timeframes,
            "stale": stale,
        }

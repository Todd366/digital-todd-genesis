from __future__ import annotations

from typing import Any, Dict, Optional

import yfinance as yf

from core.market.market_data import (
    MarketDataProvider
)

from core.market.technical_analysis import (
    TechnicalAnalyzer
)

from core.market.signal_engine import (
    GoldSignalEngine
)


class TradingBrain:

    def __init__(
        self,
        market_provider=None,
        technical_analyzer=None,
        signal_engine=None,
    ):

        self.name = "Trading Brain"

        self.market_provider = (
            market_provider
            or MarketDataProvider()
        )

        self.technical_analyzer = (
            technical_analyzer
            or TechnicalAnalyzer()
        )

        self.signal_engine = (
            signal_engine
            or GoldSignalEngine()
        )


    def _get_gold_candles(
        self
    ):

        data = yf.Ticker(
            "GC=F"
        ).history(
            period="5d",
            interval="5m",
            auto_adjust=False
        )

        if data is None or data.empty:

            raise RuntimeError(
                "No gold candle data was returned."
            )

        return data


    def analyze_gold(
        self
    ) -> Dict[str, Any]:

        # ----------------------------------------
        # 1. CURRENT MARKET SNAPSHOT
        # ----------------------------------------

        market_snapshot = (
            self.market_provider
            .get_xauusd()
        )

        market = (
            market_snapshot
            .to_dict()
        )


        # ----------------------------------------
        # 2. HISTORICAL CANDLES
        # ----------------------------------------

        candles = (
            self._get_gold_candles()
        )


        # ----------------------------------------
        # 3. TECHNICAL ANALYSIS
        # ----------------------------------------

        technical = (
            self.technical_analyzer
            .analyze(
                candles
            )
        )


        # ----------------------------------------
        # 4. SIGNAL GENERATION
        # ----------------------------------------

        signal = (
            self.signal_engine
            .generate(
                market,
                technical
            )
        )


        # ----------------------------------------
        # 5. RETURN COMPLETE ANALYSIS
        # ----------------------------------------

        return {

            "market":
                market,

            "technical":
                technical,

            "signal":
                signal,

            "success":
                True,

        }


    def evaluate(
        self,
        symbol="XAUUSD",
        human_signal=None
    ) -> Dict[str, Any]:

        normalized = (
            symbol
            .upper()
            .replace(
                "/",
                ""
            )
        )


        if normalized not in {
            "XAUUSD",
            "XAU",
            "GOLD"
        }:

            return {

                "success":
                    False,

                "error":
                    (
                        "Trading Brain currently "
                        "supports XAU/USD gold analysis."
                    ),

            }


        try:

            analysis = (
                self.analyze_gold()
            )


            decision = (
                analysis[
                    "signal"
                ][
                    "signal"
                ]
            )


            # Human input is treated as
            # additional context, not as an
            # automatic override of the
            # algorithmic analysis.

            if human_signal:

                human_action = (
                    "validate_human_signal"
                )

            else:

                human_action = None


            return {

                "success":
                    True,

                "symbol":
                    "XAUUSD",

                "market_analysis":
                    analysis,

                "human_input":
                    human_signal,

                "decision":
                    decision,

                "human_signal_action":
                    human_action,

            }


        except Exception as e:

            return {

                "success":
                    False,

                "symbol":
                    "XAUUSD",

                "decision":
                    "UNAVAILABLE",

                "error":
                    str(e),

            }

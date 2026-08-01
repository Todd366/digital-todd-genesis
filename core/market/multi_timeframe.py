from __future__ import annotations

from typing import Any, Dict, Optional

import pandas as pd

from core.trading.analysis_types import (
    ModuleFinding,
    TradingAnalysisContext,
)


class MultiTimeframeAnalyzer:
    """
    Multi-timeframe market narrative analyzer.

    Digital Todd uses this module to establish directional
    context before evaluating lower-timeframe trade setups.

    This module provides evidence only.
    It does not make the final BUY / SELL / WAIT decision.
    """

    name = "Multi-Timeframe Analyzer"

    TIMEFRAME_ORDER = (
        "D1",
        "H4",
        "H1",
        "M15",
        "M5",
        "M1",
    )

    def __init__(
        self,
        data: Optional[
            Dict[str, pd.DataFrame]
        ] = None,
    ):

        self.data = (
            data
            or {}
        )


    # --------------------------------------------------
    # BASIC VALIDATION
    # --------------------------------------------------

    def _valid(
        self,
        frame: Any
    ) -> bool:

        return (
            isinstance(
                frame,
                pd.DataFrame
            )
            and not frame.empty
            and "Close" in frame.columns
        )


    # --------------------------------------------------
    # STRUCTURE CLASSIFICATION
    # --------------------------------------------------

    def _classify_structure(
        self,
        frame: pd.DataFrame,
    ) -> Dict[str, Any]:

        if not self._valid(
            frame
        ):

            return {
                "direction": "unknown",
                "structure": "insufficient_data",
                "confidence": 0.0,
            }


        close = (
            frame["Close"]
            .astype(float)
            .dropna()
        )


        if len(close) < 20:

            return {
                "direction": "unknown",
                "structure": "insufficient_data",
                "confidence": 0.0,
            }


        # Use recent price structure relative to
        # medium and longer rolling averages.
        #
        # This is intentionally conservative.
        # Dedicated structure analysis will later
        # examine BOS, CHoCH, HH and HL explicitly.

        short_mean = (
            close
            .rolling(
                10
            )
            .mean()
            .iloc[-1]
        )

        long_mean = (
            close
            .rolling(
                20
            )
            .mean()
            .iloc[-1]
        )

        current = (
            close.iloc[-1]
        )


        if (
            current > short_mean
            and short_mean > long_mean
        ):

            direction = "bullish"

            structure = (
                "bullish_alignment"
            )

            confidence = 0.70


        elif (
            current < short_mean
            and short_mean < long_mean
        ):

            direction = "bearish"

            structure = (
                "bearish_alignment"
            )

            confidence = 0.70


        else:

            direction = "neutral"

            structure = (
                "mixed_alignment"
            )

            confidence = 0.45


        return {

            "direction":
                direction,

            "structure":
                structure,

            "confidence":
                confidence,

            "price":
                float(
                    current
                ),

            "short_mean":
                float(
                    short_mean
                ),

            "long_mean":
                float(
                    long_mean
                ),

        }


    # --------------------------------------------------
    # ANALYZE ALL TIMEFRAMES
    # --------------------------------------------------

    def analyze(
        self,
        data: Optional[
            Dict[str, pd.DataFrame]
        ] = None,
    ) -> ModuleFinding:

        frames = (
            data
            if data is not None
            else self.data
        )


        timeframe_results = {}


        for timeframe in (
            self.TIMEFRAME_ORDER
        ):

            frame = frames.get(
                timeframe
            )


            timeframe_results[
                timeframe
            ] = self._classify_structure(
                frame
            )


        valid_results = [

            result

            for result
            in timeframe_results.values()

            if result[
                "direction"
            ]
            != "unknown"

        ]


        if not valid_results:

            return ModuleFinding(

                module=(
                    "multi_timeframe"
                ),

                status=(
                    "insufficient_data"
                ),

                direction=(
                    "neutral"
                ),

                confidence=0.0,

                summary=(
                    "Insufficient multi-timeframe "
                    "data to establish a reliable "
                    "market narrative."
                ),

                evidence=[],

                risks=[
                    (
                        "Higher-timeframe direction "
                        "cannot currently be confirmed."
                    )
                ],

                data={
                    "timeframes":
                        timeframe_results
                },

            )


        bullish = sum(

            1

            for result
            in valid_results

            if result[
                "direction"
            ]
            == "bullish"

        )


        bearish = sum(

            1

            for result
            in valid_results

            if result[
                "direction"
            ]
            == "bearish"

        )


        total = len(
            valid_results
        )


        if bullish > bearish:

            direction = (
                "bullish"
            )

        elif bearish > bullish:

            direction = (
                "bearish"
            )

        else:

            direction = (
                "neutral"
            )


        agreement = (

            max(
                bullish,
                bearish
            )
            / total

        )


        confidence = min(

            0.95,

            max(
                0.35,
                agreement
            )

        )


        evidence = []


        for timeframe in (
            self.TIMEFRAME_ORDER
        ):

            result = (
                timeframe_results[
                    timeframe
                ]
            )


            if result[
                "direction"
            ] == "bullish":

                evidence.append(

                    f"{timeframe} structure "
                    f"shows bullish alignment."

                )


            elif result[
                "direction"
            ] == "bearish":

                evidence.append(

                    f"{timeframe} structure "
                    f"shows bearish alignment."

                )


        risks = []


        if agreement < 0.70:

            risks.append(

                (
                    "Timeframe alignment is mixed; "
                    "lower-timeframe signals may "
                    "conflict with broader direction."
                )

            )


        if (
            "D1"
            in timeframe_results
            and timeframe_results[
                "D1"
            ][
                "direction"
            ]
            == "unknown"
        ):

            risks.append(

                (
                    "Daily context is unavailable."
                )

            )


        if (
            "H4"
            in timeframe_results
            and timeframe_results[
                "H4"
            ][
                "direction"
            ]
            == "unknown"
        ):

            risks.append(

                (
                    "H4 context is unavailable."
                )

            )


        summary = (

            f"Multi-timeframe structure is "
            f"{direction} with "
            f"{agreement:.0%} directional "
            f"agreement across available "
            f"timeframes."

        )


        return ModuleFinding(

            module=(
                "multi_timeframe"
            ),

            status=(
                "analyzed"
            ),

            direction=(
                direction
            ),

            confidence=(
                confidence
            ),

            summary=(
                summary
            ),

            evidence=(
                evidence
            ),

            risks=(
                risks
            ),

            data={

                "timeframes":
                    timeframe_results,

                "bullish_count":
                    bullish,

                "bearish_count":
                    bearish,

                "total_valid":
                    total,

                "agreement":
                    agreement,

            },

        )


    # --------------------------------------------------
    # CONTEXT INTEGRATION
    # --------------------------------------------------

    def contribute(
        self,
        context: TradingAnalysisContext,
        data: Optional[
            Dict[str, pd.DataFrame]
        ] = None,
    ) -> TradingAnalysisContext:

        finding = self.analyze(
            data
        )

        context.add_finding(
            finding
        )

        context.timeframes = (
            finding.data.get(
                "timeframes",
                {}
            )
        )

        return context

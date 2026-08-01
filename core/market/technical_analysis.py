from __future__ import annotations

from typing import Any, Dict

import pandas as pd


class TechnicalAnalyzer:

    def __init__(self):

        self.name = "Gold Technical Analysis Engine"


    def _ema(
        self,
        series,
        period
    ):

        return series.ewm(
            span=period,
            adjust=False
        ).mean()


    def _rsi(
        self,
        series,
        period=14
    ):

        delta = series.diff()

        gains = delta.clip(
            lower=0
        )

        losses = -delta.clip(
            upper=0
        )

        average_gain = gains.ewm(
            alpha=1 / period,
            adjust=False
        ).mean()

        average_loss = losses.ewm(
            alpha=1 / period,
            adjust=False
        ).mean()

        if average_loss.iloc[-1] == 0:

            return 100.0

        relative_strength = (
            average_gain
            / average_loss
        )

        rsi = (
            100
            - (
                100
                / (
                    1
                    + relative_strength
                )
            )
        )

        return float(
            rsi.iloc[-1]
        )


    def _atr(
        self,
        data,
        period=14
    ):

        high = data["High"]

        low = data["Low"]

        close = data["Close"]

        previous_close = close.shift(
            1
        )

        ranges = pd.concat(
            [
                high - low,

                (
                    high
                    - previous_close
                ).abs(),

                (
                    low
                    - previous_close
                ).abs(),
            ],
            axis=1
        )

        true_range = ranges.max(
            axis=1
        )

        atr = true_range.ewm(
            alpha=1 / period,
            adjust=False
        ).mean()

        return float(
            atr.iloc[-1]
        )


    def analyze(
        self,
        data
    ) -> Dict[str, Any]:

        if data is None:

            raise ValueError(
                "No market data supplied."
            )


        required = {
            "Open",
            "High",
            "Low",
            "Close",
        }


        missing = (
            required
            - set(data.columns)
        )


        if missing:

            raise ValueError(
                "Missing required columns: "
                + str(sorted(missing))
            )


        if len(data) < 60:

            raise ValueError(
                "At least 60 candles are required "
                "for technical analysis."
            )


        close = data["Close"]


        ema20_series = self._ema(
            close,
            20
        )

        ema50_series = self._ema(
            close,
            50
        )


        ema20 = float(
            ema20_series.iloc[-1]
        )

        ema50 = float(
            ema50_series.iloc[-1]
        )

        price = float(
            close.iloc[-1]
        )


        rsi = self._rsi(
            close,
            14
        )


        atr = self._atr(
            data,
            14
        )


        recent = data.tail(
            20
        )


        recent_high = float(
            recent["High"].max()
        )

        recent_low = float(
            recent["Low"].min()
        )


        if (
            price > ema20
            and ema20 > ema50
        ):

            trend = "bullish"

        elif (
            price < ema20
            and ema20 < ema50
        ):

            trend = "bearish"

        else:

            trend = "neutral"


        if rsi >= 70:

            momentum = "overbought"

        elif rsi <= 30:

            momentum = "oversold"

        elif rsi > 50:

            momentum = "positive"

        else:

            momentum = "negative"


        atr_percent = (
            atr
            / price
        ) * 100


        if atr_percent >= 1.0:

            volatility = "high"

        elif atr_percent >= 0.4:

            volatility = "moderate"

        else:

            volatility = "low"


        return {

            "price": price,

            "ema20": ema20,

            "ema50": ema50,

            "rsi14": rsi,

            "atr14": atr,

            "atr_percent": atr_percent,

            "recent_high": recent_high,

            "recent_low": recent_low,

            "trend": trend,

            "momentum": momentum,

            "volatility": volatility,

        }

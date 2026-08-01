from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict


class GoldSignalEngine:

    def __init__(self):
        self.name = "Gold Signal Engine"

    def generate(
        self,
        market: Dict[str, Any],
        technical: Dict[str, Any],
    ) -> Dict[str, Any]:

        price = float(
            technical["price"]
        )

        ema20 = float(
            technical["ema20"]
        )

        ema50 = float(
            technical["ema50"]
        )

        rsi = float(
            technical["rsi14"]
        )

        atr = float(
            technical["atr14"]
        )

        trend = technical.get(
            "trend",
            "neutral"
        )

        momentum = technical.get(
            "momentum",
            "unknown"
        )

        volatility = technical.get(
            "volatility",
            "unknown"
        )

        reasons = []

        bullish_points = 0
        bearish_points = 0

        # ----------------------------------------
        # TREND
        # ----------------------------------------

        if trend == "bullish":

            bullish_points += 2

            reasons.append(
                "Price is above EMA20 and "
                "EMA20 is above EMA50."
            )

        elif trend == "bearish":

            bearish_points += 2

            reasons.append(
                "Price is below EMA20 and "
                "EMA20 is below EMA50."
            )

        else:

            reasons.append(
                "Moving-average structure is mixed."
            )

        # ----------------------------------------
        # MOMENTUM
        # ----------------------------------------

        if rsi >= 70:

            bearish_points += 1

            reasons.append(
                f"RSI14 is overbought at {rsi:.2f}."
            )

        elif rsi <= 30:

            bullish_points += 1

            reasons.append(
                f"RSI14 is oversold at {rsi:.2f}."
            )

        elif rsi > 50:

            bullish_points += 1

            reasons.append(
                f"RSI14 shows positive momentum "
                f"at {rsi:.2f}."
            )

        else:

            bearish_points += 1

            reasons.append(
                f"RSI14 shows negative momentum "
                f"at {rsi:.2f}."
            )

        # ----------------------------------------
        # SIGNAL DECISION
        # ----------------------------------------

        score = (
            bullish_points
            - bearish_points
        )

        if score >= 2:

            signal = "BUY"

        elif score <= -2:

            signal = "SELL"

        else:

            signal = "WAIT"

        # ----------------------------------------
        # ENTRY / RISK LEVELS
        # ----------------------------------------

        entry = price

        stop_loss = None
        take_profit_1 = None
        take_profit_2 = None

        if signal == "BUY":

            stop_loss = (
                price
                - (atr * 1.5)
            )

            take_profit_1 = (
                price
                + (atr * 2.0)
            )

            take_profit_2 = (
                price
                + (atr * 3.0)
            )

        elif signal == "SELL":

            stop_loss = (
                price
                + (atr * 1.5)
            )

            take_profit_1 = (
                price
                - (atr * 2.0)
            )

            take_profit_2 = (
                price
                - (atr * 3.0)
            )

        # ----------------------------------------
        # CONFIDENCE
        # ----------------------------------------

        confidence = 50

        if signal == "BUY":

            confidence += (
                bullish_points * 10
            )

        elif signal == "SELL":

            confidence += (
                bearish_points * 10
            )

        # Overbought/oversold conditions
        # reduce confidence in directional
        # continuation signals.

        if (
            signal == "BUY"
            and rsi >= 70
        ):

            confidence -= 20

        if (
            signal == "SELL"
            and rsi <= 30
        ):

            confidence -= 20

        confidence = max(
            0,
            min(
                100,
                confidence
            )
        )

        # ----------------------------------------
        # MARKET DATA METADATA
        # ----------------------------------------

        source = market.get(
            "source",
            "unknown"
        )

        timestamp = market.get(
            "timestamp"
        )

        if not timestamp:

            timestamp = datetime.now(
                timezone.utc
            ).isoformat()

        return {

            "symbol":
                market.get(
                    "symbol",
                    "XAUUSD"
                ),

            "signal":
                signal,

            "bias":
                trend,

            "confidence":
                confidence,

            "price":
                price,

            "entry":
                entry,

            "stop_loss":
                stop_loss,

            "take_profit_1":
                take_profit_1,

            "take_profit_2":
                take_profit_2,

            "rsi14":
                rsi,

            "ema20":
                ema20,

            "ema50":
                ema50,

            "atr14":
                atr,

            "momentum":
                momentum,

            "volatility":
                volatility,

            "score":
                score,

            "reasons":
                reasons,

            "source":
                source,

            "timestamp":
                timestamp,

            "disclaimer":
                (
                    "This is algorithmic market analysis, "
                    "not a guaranteed prediction or "
                    "financial advice."
                ),
        }

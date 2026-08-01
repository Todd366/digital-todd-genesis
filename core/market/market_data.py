from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Dict, Optional

import yfinance as yf


@dataclass
class MarketSnapshot:

    symbol: str
    price: float
    timestamp: str
    source: str

    bid: Optional[float] = None
    ask: Optional[float] = None
    change_percent: Optional[float] = None

    previous_close: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:

        return {
            "symbol": self.symbol,
            "price": self.price,
            "timestamp": self.timestamp,
            "source": self.source,
            "bid": self.bid,
            "ask": self.ask,
            "change_percent": self.change_percent,
            "previous_close": self.previous_close,
        }


class MarketDataProvider:

    def __init__(self):

        self.name = "Yahoo Finance Market Data"

        # GC=F is COMEX Gold Futures.
        # It is a proxy for gold market conditions,
        # not a direct XAU/USD spot feed.
        self.gold_symbol = "GC=F"


    def get_xauusd(self) -> MarketSnapshot:

        try:

            ticker = yf.Ticker(
                self.gold_symbol
            )

            history = ticker.history(
                period="2d",
                interval="1m",
                auto_adjust=False
            )

            if history.empty:

                raise RuntimeError(
                    "Yahoo Finance returned no gold market data."
                )


            latest = history.iloc[-1]


            price = float(
                latest["Close"]
            )


            if price <= 0:

                raise RuntimeError(
                    "Yahoo Finance returned an invalid gold price."
                )


            previous_close = None

            try:

                daily = ticker.history(
                    period="5d",
                    interval="1d",
                    auto_adjust=False
                )

                if len(daily) >= 2:

                    previous_close = float(
                        daily["Close"].iloc[-2]
                    )

            except Exception:

                previous_close = None


            change_percent = None

            if (
                previous_close is not None
                and previous_close > 0
            ):

                change_percent = (
                    (
                        price
                        - previous_close
                    )
                    / previous_close
                ) * 100


            return MarketSnapshot(

                symbol="XAUUSD",

                price=price,

                timestamp=datetime.now(
                    timezone.utc
                ).isoformat(),

                source=(
                    "Yahoo Finance "
                    "GC=F Gold Futures"
                ),

                bid=None,

                ask=None,

                change_percent=(
                    change_percent
                ),

                previous_close=(
                    previous_close
                ),
            )


        except Exception as e:

            raise RuntimeError(

                "Unable to retrieve live gold "
                "market data: "
                + str(e)

            ) from e


    def get_snapshot(
        self,
        symbol: str
    ) -> MarketSnapshot:

        normalized = (
            symbol
            .upper()
            .replace("/", "")
        )


        if normalized in {
            "XAUUSD",
            "GOLD",
            "XAU"
        }:

            return self.get_xauusd()


        raise ValueError(

            f"Unsupported market symbol: "
            f"{symbol}"

        )

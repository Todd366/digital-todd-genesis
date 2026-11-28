from __future__ import annotations

import pickle
import time
from pathlib import Path

import pandas as pd
import yfinance as yf
from core.paths import dt_path


class MarketDataEngine:
    """
    Centralised BSTM-X market data layer.

    Responsibilities:
    - Fetch live OHLCV data from Yahoo Finance.
    - Normalise Yahoo Finance column formats.
    - Persist successful fetches to disk.
    - Fall back to cached data when live data fails.
    - Track whether returned data is stale.
    - Build all BSTM-X analysis timeframes.
    """

    DEFAULT_TICKER = "GC=F"

    DEFAULT_CONFIG = {
        "D1": {
            "interval": "1d",
            "period": "6mo",
        },
        "H1": {
            "interval": "60m",
            "period": "1mo",
        },
        "M15": {
            "interval": "15m",
            "period": "5d",
        },
        "M1": {
            "interval": "1m",
            "period": "1d",
        },
    }

    def __init__(
        self,
        cache_path=dt_path("engines/bstm_x/cache"),
        ticker=None,
        retries=3,
        retry_delay=4,
        request_pause=2,
    ):
        self.cache = Path(cache_path)
        self.cache.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.ticker = ticker or self.DEFAULT_TICKER
        self.retries = retries
        self.retry_delay = retry_delay
        self.request_pause = request_pause

        self.last_status = {}

    # ------------------------------------------------------------------
    # CACHE
    # ------------------------------------------------------------------

    def _cache_name(
        self,
        interval,
        period,
    ):
        return f"{interval}_{period}.pkl"

    def load_cache(
        self,
        name,
    ):
        file = self.cache / name

        if not file.exists():
            return None

        try:
            with file.open(
                "rb",
            ) as f:
                return pickle.load(f)

        except Exception:
            return None

    def save_cache(
        self,
        name,
        data,
    ):
        file = self.cache / name

        try:
            with file.open(
                "wb",
            ) as f:
                pickle.dump(
                    data,
                    f,
                )

            return True

        except Exception:
            return False

    # ------------------------------------------------------------------
    # DATA NORMALISATION
    # ------------------------------------------------------------------

    @staticmethod
    def _normalise_columns(
        df,
    ):
        """
        Normalise Yahoo Finance output.

        Yahoo may return either:

            Open High Low Close Volume

        or MultiIndex columns such as:

            ('Open', 'GC=F')
            ('High', 'GC=F')

        BSTM-X internally expects:

            open high low close volume
        """

        if df is None or df.empty:
            return pd.DataFrame()

        df = df.copy()

        if isinstance(
            df.columns,
            pd.MultiIndex,
        ):
            df.columns = [
                column[0]
                if isinstance(column, tuple)
                else column
                for column in df.columns
            ]

        df.columns = [
            str(column).lower()
            for column in df.columns
        ]

        required = [
            "open",
            "high",
            "low",
            "close",
            "volume",
        ]

        missing = [
            column
            for column in required
            if column not in df.columns
        ]

        if missing:
            raise ValueError(
                f"Market data missing required columns: {missing}"
            )

        df = df[
            required
        ].copy()

        df = df.dropna()

        if not df.empty:
            df = df.sort_index()

        return df

    # ------------------------------------------------------------------
    # LIVE FETCH
    # ------------------------------------------------------------------

    def fetch(
        self,
        interval,
        period,
    ):
        """
        Fetch live market data.

        Returns:

            {
                "data": DataFrame,
                "stale": bool,
                "source": "live" | "cache" | "none",
                "error": str | None,
            }
        """

        cache_name = self._cache_name(
            interval,
            period,
        )

        last_error = None

        for attempt in range(
            1,
            self.retries + 1,
        ):

            try:
                raw = yf.download(
                    self.ticker,
                    interval=interval,
                    period=period,
                    progress=False,
                    auto_adjust=False,
                )

                data = self._normalise_columns(
                    raw,
                )

                if not data.empty:

                    self.save_cache(
                        cache_name,
                        data,
                    )

                    result = {
                        "data": data,
                        "stale": False,
                        "source": "live",
                        "error": None,
                    }

                    self.last_status[
                        cache_name
                    ] = {
                        "source": "live",
                        "stale": False,
                        "rows": len(data),
                    }

                    return result

                last_error = (
                    "Yahoo Finance returned empty data"
                )

            except Exception as exc:

                last_error = str(
                    exc
                )

            if attempt < self.retries:
                time.sleep(
                    self.retry_delay
                )

        # --------------------------------------------------------------
        # CACHE FALLBACK
        # --------------------------------------------------------------

        cached = self.load_cache(
            cache_name,
        )

        if cached is not None and not cached.empty:

            result = {
                "data": cached,
                "stale": True,
                "source": "cache",
                "error": last_error,
            }

            self.last_status[
                cache_name
            ] = {
                "source": "cache",
                "stale": True,
                "rows": len(cached),
                "error": last_error,
            }

            return result

        # --------------------------------------------------------------
        # NO DATA
        # --------------------------------------------------------------

        result = {
            "data": pd.DataFrame(),
            "stale": True,
            "source": "none",
            "error": last_error,
        }

        self.last_status[
            cache_name
        ] = {
            "source": "none",
            "stale": True,
            "rows": 0,
            "error": last_error,
        }

        return result

    # ------------------------------------------------------------------
    # TIMEFRAME BUILDING
    # ------------------------------------------------------------------

    @staticmethod
    def _resample_h4(
        h1,
    ):
        """
        Build H4 candles from H1 data.
        """

        if h1 is None or h1.empty:
            return pd.DataFrame()

        required = [
            "open",
            "high",
            "low",
            "close",
            "volume",
        ]

        missing = [
            column
            for column in required
            if column not in h1.columns
        ]

        if missing:
            raise ValueError(
                f"H1 data missing columns: {missing}"
            )

        h4 = (
            h1.resample("4h")
            .agg(
                {
                    "open": "first",
                    "high": "max",
                    "low": "min",
                    "close": "last",
                    "volume": "sum",
                }
            )
            .dropna()
        )

        return h4

    def get_timeframes(
        self,
    ):
        """
        Build the complete BSTM-X timeframe stack.

        Returns:

            timeframes:
                {
                    "D1": DataFrame,
                    "H4": DataFrame,
                    "H1": DataFrame,
                    "M15": DataFrame,
                    "M1": DataFrame,
                }

            stale:
                {
                    "D1": bool,
                    "H4": bool,
                    "H1": bool,
                    "M15": bool,
                    "M1": bool,
                }
        """

        timeframes = {}
        stale = {}

        # --------------------------------------------------------------
        # D1
        # --------------------------------------------------------------

        d1_result = self.fetch(
            **self.DEFAULT_CONFIG["D1"],
        )

        timeframes["D1"] = d1_result[
            "data"
        ]

        stale["D1"] = d1_result[
            "stale"
        ]

        time.sleep(
            self.request_pause
        )

        # --------------------------------------------------------------
        # H1
        # --------------------------------------------------------------

        h1_result = self.fetch(
            **self.DEFAULT_CONFIG["H1"],
        )

        h1 = h1_result[
            "data"
        ]

        timeframes["H1"] = h1

        stale["H1"] = h1_result[
            "stale"
        ]

        # --------------------------------------------------------------
        # H4
        # --------------------------------------------------------------

        timeframes["H4"] = self._resample_h4(
            h1,
        )

        stale["H4"] = h1_result[
            "stale"
        ]

        time.sleep(
            self.request_pause
        )

        # --------------------------------------------------------------
        # M15
        # --------------------------------------------------------------

        m15_result = self.fetch(
            **self.DEFAULT_CONFIG["M15"],
        )

        timeframes["M15"] = m15_result[
            "data"
        ]

        stale["M15"] = m15_result[
            "stale"
        ]

        time.sleep(
            self.request_pause
        )

        # --------------------------------------------------------------
        # M1
        # --------------------------------------------------------------

        m1_result = self.fetch(
            **self.DEFAULT_CONFIG["M1"],
        )

        timeframes["M1"] = m1_result[
            "data"
        ]

        stale["M1"] = m1_result[
            "stale"
        ]

        return timeframes, stale

    # ------------------------------------------------------------------
    # HEALTH / STATUS
    # ------------------------------------------------------------------

    def status(
        self,
    ):
        return {
            "cache": str(
                self.cache
            ),
            "ticker": self.ticker,
            "ready": True,
            "last_status": self.last_status,
        }

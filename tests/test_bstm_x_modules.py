"""
Robustness tests for the BSTM-X 8-module analysis stack
(engines/bstm_x/core/analysis_modules.py).

These are pure-function tests against synthetic OHLC data --
no network, no live server, no engine construction needed. They
exist because this code makes real trading decisions and had
zero test coverage before 2026-09-03.

Verified locally before shipping: all 7 registered modules plus
find_swings survive 0..200 row inputs, flat/zero-volatility
price series, and NaN gaps (real data-feed dropouts) without
raising, and always return the documented insight() contract
with bias in {-1,0,1} and confidence in [0,100].
"""

import sys
import types
import unittest

# analysis_modules.py itself only needs numpy, but importing it
# through the engines.bstm_x package __init__ chain pulls in
# sibling modules that import yfinance. Stub it so these tests
# don't need network or the real dependency installed.
if "yfinance" not in sys.modules:
    sys.modules["yfinance"] = types.ModuleType("yfinance")

import numpy as np
import pandas as pd

from engines.bstm_x.core.analysis_modules import MODULES, find_swings

EXPECTED_KEYS = {
    "bias", "confidence", "observation",
    "evidence", "for", "against", "conclusion",
}


def make_ohlc(n, seed=42):
    if n == 0:
        return pd.DataFrame(columns=["open", "high", "low", "close"])
    rng = np.random.RandomState(seed)
    price = 2400 + np.cumsum(rng.randn(n) * 2)
    df = pd.DataFrame({
        "open": price,
        "close": price + rng.randn(n) * 0.5,
    })
    df["high"] = df[["open", "close"]].max(axis=1) + np.abs(rng.randn(n))
    df["low"] = df[["open", "close"]].min(axis=1) - np.abs(rng.randn(n))
    return df


def assert_valid_insight(testcase, result, label):
    testcase.assertIsInstance(result, dict, f"{label}: not a dict")
    testcase.assertEqual(
        set(result.keys()), EXPECTED_KEYS, f"{label}: bad keys"
    )
    testcase.assertIn(
        result["bias"], (-1, 0, 1), f"{label}: bad bias"
    )
    testcase.assertTrue(
        0 <= result["confidence"] <= 100,
        f"{label}: confidence out of range"
    )


class TestBSTMXModulesEdgeCaseSizes(unittest.TestCase):
    """Every module, across a spread of row counts including the
    ones most likely to hit off-by-one guard conditions (19/20/21
    around common 20-candle lookback windows)."""

    SIZES = [0, 1, 3, 5, 7, 10, 15, 19, 20, 21, 25, 30, 50, 100, 200]

    def test_all_modules_survive_all_sizes(self):
        for n in self.SIZES:
            df = make_ohlc(n)
            for name, fn in MODULES.items():
                with self.subTest(size=n, module=name):
                    result = fn(df)
                    assert_valid_insight(
                        self, result, f"{name} (n={n})"
                    )

    def test_find_swings_survives_all_sizes(self):
        for n in self.SIZES:
            df = make_ohlc(n)
            with self.subTest(size=n):
                highs, lows = find_swings(df)
                self.assertIsInstance(highs, list)
                self.assertIsInstance(lows, list)


class TestBSTMXModulesRealWorldDataIssues(unittest.TestCase):
    """Real market feeds aren't clean synthetic data -- flat
    (illiquid/halted) periods and NaN gaps (feed dropouts) are
    normal and must not crash the analysis stack."""

    def test_flat_zero_volatility_price(self):
        flat = pd.DataFrame({
            "open": [2400.0] * 50,
            "close": [2400.0] * 50,
            "high": [2400.0] * 50,
            "low": [2400.0] * 50,
        })
        for name, fn in MODULES.items():
            with self.subTest(module=name):
                result = fn(flat)
                assert_valid_insight(self, result, f"{name} (flat)")

    def test_nan_gap_mid_series(self):
        df = make_ohlc(60, seed=1)
        df.loc[20:25, ["open", "high", "low", "close"]] = np.nan
        for name, fn in MODULES.items():
            with self.subTest(module=name):
                result = fn(df)
                assert_valid_insight(
                    self, result, f"{name} (nan_gap)"
                )


if __name__ == "__main__":
    unittest.main()

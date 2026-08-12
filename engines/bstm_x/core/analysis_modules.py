from __future__ import annotations

import numpy as np


VALID_THRESHOLD = 40


def find_swings(
    df,
    left=3,
    right=3,
):
    highs = []
    lows = []

    if df is None or len(df) < left + right + 1:
        return highs, lows

    h = df["high"].values
    l = df["low"].values

    for i in range(
        left,
        len(df) - right,
    ):
        wh = h[
            i - left:
            i + right + 1
        ]

        wl = l[
            i - left:
            i + right + 1
        ]

        if (
            h[i] == wh.max()
            and (wh == h[i]).sum() == 1
        ):
            highs.append(i)

        if (
            l[i] == wl.min()
            and (wl == l[i]).sum() == 1
        ):
            lows.append(i)

    return highs, lows


def insight(
    bias,
    confidence,
    observation,
    evidence,
    for_pts,
    against_pts,
    conclusion,
):
    return {
        "bias": bias,
        "confidence": confidence,
        "observation": observation,
        "evidence": evidence,
        "for": for_pts,
        "against": against_pts,
        "conclusion": conclusion,
    }


def module_structure_legacy(df):
    if len(df) < 12:
        return insight(
            0,
            5,
            "Not enough candles to map swings yet.",
            "",
            [],
            [],
            "Insufficient data to read structure.",
        )

    highs, lows = find_swings(df)

    if len(highs) < 2 or len(lows) < 2:
        return insight(
            0,
            15,
            "Swing points forming but not enough confirmed yet.",
            "",
            [],
            ["Structure still forming"],
            "Wait for more swings before trusting structure.",
        )

    prev_h = df["high"].iloc[highs[-2]]
    last_h = df["high"].iloc[highs[-1]]
    prev_l = df["low"].iloc[lows[-2]]
    last_l = df["low"].iloc[lows[-1]]
    price = df["close"].iloc[-1]

    trend = (
        1
        if last_h > prev_h and last_l > prev_l
        else -1
        if last_h < prev_h and last_l < prev_l
        else 0
    )

    event = None

    if price > last_h:
        event = (
            "BOS bullish — price closed beyond last swing high"
        )
    elif price < last_l:
        event = (
            "BOS bearish — price closed beyond last swing low"
        )

    bias = trend

    if event:
        bias = 1 if "bullish" in event else -1

    confidence = (
        80
        if event
        else 45
        if trend != 0
        else 15
    )

    observation = (
        f"Swings: "
        f"{prev_h:.2f}->{last_h:.2f} highs, "
        f"{prev_l:.2f}->{last_l:.2f} lows. "
        f"Price now {price:.2f}."
    )

    for_pts = []
    against_pts = []

    if bias == 1:
        for_pts.append(
            event
            or "Higher highs and higher lows intact"
        )

    if bias == -1:
        for_pts.append(
            event
            or "Lower highs and lower lows intact"
        )

    if confidence < 60:
        against_pts.append(
            "No confirmed break yet — structure could still fail"
        )

    conclusion = (
        f"{'Bullish' if bias == 1 else 'Bearish' if bias == -1 else 'Neutral'} "
        f"structure, confidence {confidence}%."
    )

    return insight(
        bias,
        confidence,
        observation,
        event or "No break yet",
        for_pts,
        against_pts,
        conclusion,
    )


# ============================================================
# MODULE 1 REBUILD -- major-leg structure with BOS memory
# and consolidation detection, matching manual analysis rules:
#   - small opposite candles inside a bigger move = pullback,
#     not a separate leg
#   - bias reflects the dominant multi-leg trend, not just the
#     two most recent micro-swings
#   - price ranging inside the last major leg without breaking
#     it = consolidating, not a fresh trend
# ============================================================

MAJOR_SWING_MIN_PCT = 0.02
CONSOLIDATION_LOOKBACK = 15
MAJOR_LEG_MEMORY = 4


def _filter_major_swings(df, highs, lows, min_pct=MAJOR_SWING_MIN_PCT):
    points = []
    for i in highs:
        points.append((i, df["high"].iloc[i], "high"))
    for i in lows:
        points.append((i, df["low"].iloc[i], "low"))
    points.sort(key=lambda p: p[0])

    if not points:
        return [], []

    major = [points[0]]
    for point in points[1:]:
        last_idx, last_price, last_kind = major[-1]
        idx, price, kind = point
        threshold = last_price * min_pct

        if kind == last_kind:
            if kind == "high" and price > last_price:
                major[-1] = point
            elif kind == "low" and price < last_price:
                major[-1] = point
            continue

        if abs(price - last_price) < threshold:
            continue

        major.append(point)

    major_highs = [p for p in major if p[2] == "high"]
    major_lows = [p for p in major if p[2] == "low"]
    return major_highs, major_lows


def module_structure_v2(df):
    highs, lows = find_swings(df)

    major_highs, major_lows = _filter_major_swings(df, highs, lows)

    if len(major_highs) < 2 or len(major_lows) < 2:
        return module_structure_legacy(df)

    recent_highs = major_highs[-MAJOR_LEG_MEMORY:]
    recent_lows = major_lows[-MAJOR_LEG_MEMORY:]

    net_high_move = recent_highs[-1][1] - recent_highs[0][1]
    net_low_move = recent_lows[-1][1] - recent_lows[0][1]

    if net_high_move > 0 and net_low_move > 0:
        dominant = 1
    elif net_high_move < 0 and net_low_move < 0:
        dominant = -1
    else:
        dominant = 0

    last_major_high = major_highs[-1][1]
    last_major_low = major_lows[-1][1]
    price = df["close"].iloc[-1]

    event = None
    if price > last_major_high:
        event = "BOS bullish — price closed beyond last MAJOR swing high"
    elif price < last_major_low:
        event = "BOS bearish — price closed beyond last MAJOR swing low"

    bias = dominant
    if event:
        bias = 1 if "bullish" in event else -1

    lookback_df = df.iloc[-CONSOLIDATION_LOOKBACK:]
    inside_range = (
        lookback_df["high"].max() <= last_major_high
        and lookback_df["low"].min() >= last_major_low
    )

    state = "trending"
    if not event and inside_range and len(df) >= CONSOLIDATION_LOOKBACK:
        state = "consolidating"

    confidence = 80 if event else (45 if dominant != 0 else 15)
    if state == "consolidating":
        confidence = min(confidence, 40)

    label = (
        "Bullish" if bias == 1
        else "Bearish" if bias == -1
        else "Neutral"
    )
    conclusion_suffix = " / Consolidating" if state == "consolidating" else ""

    observation = (
        f"Major legs tracked: {recent_lows[0][1]:.2f}..{recent_highs[-1][1]:.2f} "
        f"across {len(recent_highs) + len(recent_lows)} major swings. "
        f"Price now {price:.2f}, last major high {last_major_high:.2f}, "
        f"last major low {last_major_low:.2f}."
    )

    for_pts = []
    against_pts = []

    if bias == 1:
        for_pts.append(
            event or "Higher major highs and higher major lows across tracked legs"
        )
    if bias == -1:
        for_pts.append(
            event or "Lower major highs and lower major lows across tracked legs"
        )
    if state == "consolidating":
        against_pts.append(
            f"Price has stayed inside the last major leg's range for "
            f"{CONSOLIDATION_LOOKBACK}+ candles without breaking it"
        )
    if confidence < 60 and not against_pts:
        against_pts.append("No confirmed major break yet — structure could still fail")

    conclusion = f"{label} structure{conclusion_suffix}, confidence {confidence}%."

    return insight(
        bias,
        confidence,
        observation,
        event or "No major break yet",
        for_pts,
        against_pts,
        conclusion,
    )


def module_structure(df):
    if len(df) < 12:
        return insight(
            0,
            5,
            "Not enough candles to map swings yet.",
            "",
            [],
            [],
            "Insufficient data to read structure.",
        )
    try:
        return module_structure_v2(df)
    except Exception:
        return module_structure_legacy(df)


def module_liquidity(df, lookback=25):
    if len(df) < lookback:
        return insight(
            0,
            5,
            "Not enough candles for liquidity mapping.",
            "",
            [],
            [],
            "Insufficient data.",
        )

    recent = (
        df.tail(lookback)
        .reset_index(drop=True)
    )

    # The final candle is the candle being tested.
    # It must not be allowed to define the liquidity pool.
    pool_data = recent.iloc[:-1]

    if len(pool_data) < 7:
        return insight(
            0,
            5,
            "Not enough completed candles for liquidity mapping.",
            "",
            [],
            [],
            "Insufficient data.",
        )

    highs, lows = find_swings(pool_data)

    if not highs or not lows:
        return insight(
            0,
            15,
            "No clear liquidity pools identified yet.",
            "",
            [],
            [],
            "Wait for cleaner swings.",
        )

    pool_high = pool_data["high"].iloc[highs].max()
    pool_low = pool_data["low"].iloc[lows].min()

    last = recent.iloc[-1]

    swept_low = (
        last["low"] < pool_low
        and last["close"] > pool_low
    )

    swept_high = (
        last["high"] > pool_high
        and last["close"] < pool_high
    )

    bias = (
        1
        if swept_low
        else -1
        if swept_high
        else 0
    )

    confidence = (
        78
        if swept_low or swept_high
        else 20
    )

    observation = (
        f"Liquidity pool high "
        f"{pool_high:.2f}, pool low "
        f"{pool_low:.2f}. "
        f"Last candle range "
        f"{last['low']:.2f}-"
        f"{last['high']:.2f}."
    )

    evidence = (
        "Swept below lows and reclaimed — "
        "stops likely collected, buyers stepped in"
        if swept_low
        else
        "Swept above highs and rejected — "
        "stops likely collected, sellers stepped in"
        if swept_high
        else
        "No sweep detected — liquidity pools still resting untouched"
    )

    for_pts = [evidence] if bias != 0 else []

    against_pts = (
        []
        if bias != 0
        else [
            "Untouched liquidity still nearby — "
            "price may still be drawn to it before any move"
        ]
    )

    conclusion = (
        f"{'Bullish' if bias == 1 else 'Bearish' if bias == -1 else 'No'} "
        f"liquidity event, confidence {confidence}%."
    )

    return insight(
        bias,
        confidence,
        observation,
        evidence,
        for_pts,
        against_pts,
        conclusion,
    )


def module_psych(df):
    if df.empty:
        return insight(
            0,
            5,
            "No data.",
            "",
            [],
            [],
            "Insufficient data.",
        )

    price = df["close"].iloc[-1]
    level = round(price / 50) * 50
    distance = price - level

    bias = (
        1
        if -3 < distance < 0
        else -1
        if 0 < distance < 3
        else 0
    )

    confidence = 55 if bias != 0 else 20

    observation = (
        f"Price {price:.2f} sits "
        f"{distance:+.2f} from round level "
        f"{level}."
    )

    evidence = (
        "Approaching level from below, may find support"
        if bias == 1
        else
        "Approaching level from above, may find resistance"
        if bias == -1
        else
        "Not near a major round level right now"
    )

    return insight(
        bias,
        confidence,
        observation,
        evidence,
        [evidence] if bias else [],
        [] if bias else ["No psychological magnet nearby"],
        f"{'Bullish' if bias == 1 else 'Bearish' if bias == -1 else 'Neutral'} "
        f"lean near level, confidence {confidence}%.",
    )


def module_order_flow(df):
    if len(df) < 10:
        return insight(
            0,
            5,
            "Not enough candles.",
            "",
            [],
            [],
            "Insufficient data.",
        )

    body = (
        df["close"] - df["open"]
    ).tail(10)

    candle_range = (
        df["high"] - df["low"]
    ).tail(10).replace(0, np.nan)

    aggregate = (
        body / candle_range
    ).mean()

    if np.isnan(aggregate):
        aggregate = 0.0

    bias = (
        1
        if aggregate > 0.15
        else -1
        if aggregate < -0.15
        else 0
    )

    confidence = (
        min(90, int(abs(aggregate) * 200))
        if bias
        else 20
    )

    observation = (
        "Average candle body/range ratio "
        f"over last 10 candles: {aggregate:.2f}."
    )

    evidence = (
        "Buyers showing displacement/aggression"
        if bias == 1
        else
        "Sellers showing displacement/aggression"
        if bias == -1
        else
        "Balanced, no clear aggression from either side"
    )

    return insight(
        bias,
        confidence,
        observation,
        evidence,
        [evidence] if bias else [],
        [] if bias else ["No decisive momentum yet"],
        f"Order flow "
        f"{'bullish' if bias == 1 else 'bearish' if bias == -1 else 'neutral'}, "
        f"confidence {confidence}%.",
    )


def module_fvg(df):
    if len(df) < 3:
        return insight(
            0,
            5,
            "Not enough candles.",
            "",
            [],
            [],
            "Insufficient data.",
        )

    c1 = df.iloc[-3]
    c3 = df.iloc[-1]

    bullish_fvg = c1["high"] < c3["low"]
    bearish_fvg = c1["low"] > c3["high"]

    bias = (
        1
        if bullish_fvg
        else -1
        if bearish_fvg
        else 0
    )

    confidence = 50 if bias else 15

    observation = (
        f"3-candle gap check: "
        f"c1 high {c1['high']:.2f}, "
        f"c3 low {c3['low']:.2f}."
    )

    evidence = (
        "Bullish imbalance left below current price — "
        "may act as magnet/support"
        if bullish_fvg
        else
        "Bearish imbalance left above current price — "
        "may act as magnet/resistance"
        if bearish_fvg
        else
        "No fresh imbalance"
    )

    return insight(
        bias,
        confidence,
        observation,
        evidence,
        [evidence] if bias else [],
        [],
        f"FVG "
        f"{'bullish' if bias == 1 else 'bearish' if bias == -1 else 'neutral'}, "
        f"confidence {confidence}%.",
    )


def module_true_open(df):
    if df.empty:
        return insight(
            0,
            5,
            "No data.",
            "",
            [],
            [],
            "Insufficient data.",
        )

    day = df.tail(min(len(df), 30))

    true_open = day["open"].iloc[0]
    price = df["close"].iloc[-1]

    difference = price - true_open

    bias = (
        1
        if difference > 0
        else -1
        if difference < 0
        else 0
    )

    confidence = (
        min(70, int(abs(difference) * 5))
        if bias
        else 10
    )

    observation = (
        f"Price {price:.2f} vs true open "
        f"{true_open:.2f} = "
        f"{difference:+.2f}."
    )

    evidence = (
        "Trading above true open — buyers in control of the session"
        if bias == 1
        else
        "Trading below true open — sellers in control of the session"
        if bias == -1
        else
        "Sitting right at true open"
    )

    return insight(
        bias,
        confidence,
        observation,
        evidence,
        [evidence] if bias else [],
        [],
        f"{'Bullish' if bias == 1 else 'Bearish' if bias == -1 else 'Neutral'} "
        f"vs true open, confidence {confidence}%.",
    )


def module_quarterly(df):
    if len(df) < 20:
        return insight(
            0,
            5,
            "Not enough candles.",
            "",
            [],
            [],
            "Insufficient data.",
        )

    recent = df.tail(20)

    range_high = recent["high"].max()
    range_low = recent["low"].min()
    price = df["close"].iloc[-1]

    range_size = range_high - range_low

    position = (
        (price - range_low) / range_size
        if range_size
        else 0.5
    )

    if position < 0.25:
        bias = 1
        confidence = 55
        zone = "lower quarter (accumulation/reversal zone)"

    elif position > 0.75:
        bias = -1
        confidence = 55
        zone = "upper quarter (distribution/reversal zone)"

    else:
        bias = 0
        confidence = 20
        zone = "mid-range (expansion zone)"

    observation = (
        f"Price sits at "
        f"{position:.2f} of the "
        f"last-20-candle range."
    )

    evidence = (
        f"Currently in the {zone}."
    )

    against = (
        [
            "Expansion phase — reversal less likely "
            "until range edge reached"
        ]
        if bias == 0
        else []
    )

    return insight(
        bias,
        confidence,
        observation,
        evidence,
        [evidence] if bias else [],
        against,
        f"Quarterly position suggests "
        f"{'reversal-up' if bias == 1 else 'reversal-down' if bias == -1 else 'continuation'} "
        f"bias, confidence {confidence}%.",
    )


MODULES = {
    "structure": module_structure,
    "liquidity": module_liquidity,
    "psych": module_psych,
    "order_flow": module_order_flow,
    "fvg": module_fvg,
    "true_open": module_true_open,
    "quarterly": module_quarterly,
}

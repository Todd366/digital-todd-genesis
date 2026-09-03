import json, os, time, pickle, subprocess
from datetime import datetime, timezone
import numpy as np
import pandas as pd
import yfinance as yf

import requests

SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
SUPABASE_SERVICE_KEY = os.environ.get("SUPABASE_SERVICE_KEY", "")

def _supabase_push(table, payload, upsert_conflict=None):
    """Fire-and-forget push to Supabase. Never blocks or crashes the trading loop."""
    if not SUPABASE_URL or not SUPABASE_SERVICE_KEY:
        return
    try:
        url = f"{SUPABASE_URL}/rest/v1/{table}"
        if upsert_conflict:
            url += f"?on_conflict={upsert_conflict}"
        headers = {
            "apikey": SUPABASE_SERVICE_KEY,
            "Authorization": f"Bearer {SUPABASE_SERVICE_KEY}",
            "Content-Type": "application/json",
            "Prefer": "resolution=merge-duplicates,return=minimal" if upsert_conflict else "return=minimal",
        }
        requests.post(url, headers=headers, json=payload, timeout=5)
    except Exception:
        pass

TICKER = "GC=F"
BASE_DIR = os.path.dirname(__file__)
JOURNAL_PATH = os.path.join(BASE_DIR, "journal.json")
STATE_PATH = os.path.join(BASE_DIR, "state.json")
CACHE_DIR = os.path.join(BASE_DIR, "cache")
os.makedirs(CACHE_DIR, exist_ok=True)
VALID_THRESHOLD = 40
# D1 dominates direction; M1 confirms rather than steers (per Todd's revision)
TF_WEIGHTS = {"D1": 5, "H4": 3, "H1": 2, "M15": 1, "M1": 0.5}
# Confidence formula weights: agreement / avg-module-confidence / evidence-density
CONF_WEIGHTS = {"agreement": 0.40, "avg_conf": 0.35, "density": 0.25}
FRESHNESS_MULTIPLIER = {0: 1.00, 1: 0.95, 2: 0.90}  # 3+ stale -> 0.80 (fallback below)

# ---------------- DATA (with retry + disk cache fallback) ----------------

def fetch(interval, period, retries=3, delay=4):
    cache_file = os.path.join(CACHE_DIR, f"{interval}_{period}.pkl")
    for attempt in range(retries):
        try:
            df = yf.download(TICKER, interval=interval, period=period, progress=False)
            if not df.empty:
                df.columns = [c[0] if isinstance(c, tuple) else c for c in df.columns]
                df = df.rename(columns=str.lower).dropna()
                with open(cache_file, "wb") as f:
                    pickle.dump(df, f)
                return df, False
        except Exception:
            pass
        if attempt < retries - 1:
            time.sleep(delay)
    if os.path.exists(cache_file):
        with open(cache_file, "rb") as f:
            df = pickle.load(f)
        print(f"[WARN] Live fetch failed for {interval}/{period} after {retries} tries — using last cached data.")
        return df, True
    print(f"[WARN] Live fetch failed for {interval}/{period} — no cache available, timeframe will be empty.")
    return pd.DataFrame(), True

def get_timeframes():
    tf, stale = {}, {}
    tf["D1"], stale["D1"] = fetch("1d", "6mo")
    time.sleep(2)
    h1, h1_stale = fetch("60m", "1mo")
    tf["H1"], stale["H1"] = h1, h1_stale
    tf["H4"] = h1.resample("4h").agg({"open":"first","high":"max","low":"min","close":"last","volume":"sum"}).dropna() if not h1.empty else h1
    stale["H4"] = h1_stale
    time.sleep(2)
    tf["M15"], stale["M15"] = fetch("15m", "5d")
    time.sleep(2)
    tf["M1"], stale["M1"] = fetch("1m", "1d")
    return tf, stale

def find_swings(df, left=3, right=3):
    highs, lows = [], []
    h, l = df["high"].values, df["low"].values
    for i in range(left, len(df) - right):
        wh, wl = h[i-left:i+right+1], l[i-left:i+right+1]
        if h[i] == wh.max() and (wh == h[i]).sum() == 1: highs.append(i)
        if l[i] == wl.min() and (wl == l[i]).sum() == 1: lows.append(i)
    return highs, lows

def insight(bias, confidence, observation, evidence, for_pts, against_pts, conclusion):
    return {"bias": bias, "confidence": confidence, "observation": observation, "evidence": evidence,
            "for": for_pts, "against": against_pts, "conclusion": conclusion}

# ---------------- REASONING MODULES ----------------

def module_structure(df):
    if len(df) < 12:
        return insight(0, 5, "Not enough candles to map swings yet.", "", [], [], "Insufficient data to read structure.")
    highs, lows = find_swings(df)
    if len(highs) < 2 or len(lows) < 2:
        return insight(0, 15, "Swing points forming but not enough confirmed yet.", "", [], ["Structure still forming"], "Wait for more swings before trusting structure.")
    prev_h, last_h = df["high"].iloc[highs[-2]], df["high"].iloc[highs[-1]]
    prev_l, last_l = df["low"].iloc[lows[-2]], df["low"].iloc[lows[-1]]
    price = df["close"].iloc[-1]
    trend = 1 if (last_h > prev_h and last_l > prev_l) else (-1 if (last_h < prev_h and last_l < prev_l) else 0)
    event = None
    if price > last_h: event = "BOS bullish — price closed beyond last swing high"
    elif price < last_l: event = "BOS bearish — price closed beyond last swing low"
    if trend == 1 and prev_h > last_h: event = "CHOCH bullish — bearish structure just broke upward"
    if trend == -1 and prev_l < last_l: event = "CHOCH bearish — bullish structure just broke downward"
    bias = trend
    if event: bias = 1 if "bullish" in event else -1
    conf = 80 if event else (45 if trend != 0 else 15)
    obs = f"Swings: {prev_h:.2f}->{last_h:.2f} (highs), {prev_l:.2f}->{last_l:.2f} (lows). Price now {price:.2f}."
    for_pts, against_pts = [], []
    if bias == 1: for_pts.append(event or "Higher highs and higher lows intact")
    if bias == -1: for_pts.append(event or "Lower highs and lower lows intact")
    if conf < 60: against_pts.append("No confirmed break yet — structure could still fail")
    concl = f"{'Bullish' if bias==1 else 'Bearish' if bias==-1 else 'Neutral'} structure, confidence {conf}%."
    return insight(bias, conf, obs, event or "No break yet", for_pts, against_pts, concl)

def module_liquidity(df, lookback=25):
    if len(df) < lookback:
        return insight(0, 5, "Not enough candles for liquidity mapping.", "", [], [], "Insufficient data.")
    highs, lows = find_swings(df.tail(lookback).reset_index(drop=True))
    recent = df.tail(lookback).reset_index(drop=True)
    if not highs or not lows:
        return insight(0, 15, "No clear liquidity pools identified yet.", "", [], [], "Wait for cleaner swings.")
    pool_high, pool_low = recent["high"].iloc[highs].max(), recent["low"].iloc[lows].min()
    last = recent.iloc[-1]
    swept_low = last["low"] < pool_low and last["close"] > pool_low
    swept_high = last["high"] > pool_high and last["close"] < pool_high
    bias = 1 if swept_low else (-1 if swept_high else 0)
    conf = 78 if (swept_low or swept_high) else 20
    obs = f"Liquidity pool high {pool_high:.2f}, pool low {pool_low:.2f}. Last candle range {last['low']:.2f}-{last['high']:.2f}."
    ev = "Swept below lows and reclaimed — stops likely collected, buyers stepped in" if swept_low else \
         "Swept above highs and rejected — stops likely collected, sellers stepped in" if swept_high else \
         "No sweep detected — liquidity pools still resting untouched"
    for_pts = [ev] if bias != 0 else []
    against_pts = [] if bias != 0 else ["Untouched liquidity still nearby — price may still be drawn to it before any move"]
    concl = f"{'Bullish' if bias==1 else 'Bearish' if bias==-1 else 'No'} liquidity event, confidence {conf}%."
    return insight(bias, conf, obs, ev, for_pts, against_pts, concl)

def module_psych(df):
    if df.empty: return insight(0, 5, "No data.", "", [], [], "Insufficient data.")
    price = df["close"].iloc[-1]
    lvl = round(price / 50) * 50
    dist = price - lvl
    bias = 1 if -3 < dist < 0 else (-1 if 0 < dist < 3 else 0)
    conf = 55 if bias != 0 else 20
    obs = f"Price {price:.2f} sits {dist:+.2f} from round level {lvl}."
    ev = "Approaching level from below, may find support" if bias == 1 else "Approaching level from above, may find resistance" if bias == -1 else "Not near a major round level right now"
    return insight(bias, conf, obs, ev, [ev] if bias else [], [] if bias else ["No psychological magnet nearby"], f"{'Bullish' if bias==1 else 'Bearish' if bias==-1 else 'Neutral'} lean near level, confidence {conf}%.")

def module_order_flow(df):
    if len(df) < 10: return insight(0, 5, "Not enough candles.", "", [], [], "Insufficient data.")
    body = (df["close"] - df["open"]).tail(10)
    rng = (df["high"] - df["low"]).tail(10).replace(0, np.nan)
    agg = (body / rng).mean()
    bias = 1 if agg > 0.15 else (-1 if agg < -0.15 else 0)
    conf = min(90, int(abs(agg) * 200)) if bias else 20
    obs = f"Average candle body/range ratio over last 10 candles: {agg:.2f}."
    ev = "Buyers showing displacement/aggression" if bias == 1 else "Sellers showing displacement/aggression" if bias == -1 else "Balanced, no clear aggression from either side"
    return insight(bias, conf, obs, ev, [ev] if bias else [], [] if bias else ["No decisive momentum yet"], f"Order flow {'bullish' if bias==1 else 'bearish' if bias==-1 else 'neutral'}, confidence {conf}%.")

def module_fvg(df):
    if len(df) < 3: return insight(0, 5, "Not enough candles.", "", [], [], "Insufficient data.")
    c1, c3 = df.iloc[-3], df.iloc[-1]
    bullish_fvg, bearish_fvg = c1["high"] < c3["low"], c1["low"] > c3["high"]
    bias = 1 if bullish_fvg else (-1 if bearish_fvg else 0)
    conf = 50 if bias else 15
    obs = f"3-candle gap check: c1 high {c1['high']:.2f}, c3 low {c3['low']:.2f}."
    ev = "Bullish imbalance left below current price — may act as magnet/support" if bullish_fvg else \
         "Bearish imbalance left above current price — may act as magnet/resistance" if bearish_fvg else "No fresh imbalance"
    return insight(bias, conf, obs, ev, [ev] if bias else [], [], f"FVG {'bullish' if bias==1 else 'bearish' if bias==-1 else 'neutral'}, confidence {conf}%.")

def module_true_open(df):
    if df.empty: return insight(0, 5, "No data.", "", [], [], "Insufficient data.")
    day = df.tail(min(len(df), 30))
    to = day["open"].iloc[0]
    price = df["close"].iloc[-1]
    diff = price - to
    bias = 1 if diff > 0 else (-1 if diff < 0 else 0)
    conf = min(70, int(abs(diff) * 5)) if bias else 10
    obs = f"Price {price:.2f} vs true open {to:.2f} = {diff:+.2f}."
    ev = "Trading above true open — buyers in control of the session" if bias == 1 else "Trading below true open — sellers in control of the session" if bias == -1 else "Sitting right at true open"
    return insight(bias, conf, obs, ev, [ev] if bias else [], [], f"{'Bullish' if bias==1 else 'Bearish' if bias==-1 else 'Neutral'} vs true open, confidence {conf}%.")

def module_quarterly(df):
    if len(df) < 20: return insight(0, 5, "Not enough candles.", "", [], [], "Insufficient data.")
    recent = df.tail(20)
    rng = recent["high"].max() - recent["low"].min()
    pos = (df["close"].iloc[-1] - recent["low"].min()) / rng if rng else 0.5
    if pos < 0.25: bias, conf, zone = 1, 55, "lower quarter (accumulation/reversal zone)"
    elif pos > 0.75: bias, conf, zone = -1, 55, "upper quarter (distribution/reversal zone)"
    else: bias, conf, zone = 0, 20, "mid-range (expansion zone)"
    obs = f"Price sits at {pos:.2f} of the last-20-candle range."
    ev = f"Currently in the {zone}."
    against = ["Expansion phase — reversal less likely until range edge reached"] if bias == 0 else []
    return insight(bias, conf, obs, ev, [ev] if bias else [], against, f"Quarterly position suggests {'reversal-up' if bias==1 else 'reversal-down' if bias==-1 else 'continuation'} bias, confidence {conf}%.")

def module_risk(df, direction):
    if df.empty: return {}
    price = df["close"].iloc[-1]
    atr = (df["high"] - df["low"]).tail(14).mean()
    sl_dist = min(atr * 1.5, 8.0)
    if direction > 0: sl, tp1, tp2 = price - sl_dist, price + sl_dist*1.5, price + sl_dist*2.5
    elif direction < 0: sl, tp1, tp2 = price + sl_dist, price - sl_dist*1.5, price - sl_dist*2.5
    else: sl = tp1 = tp2 = price
    return {"entry": round(float(price),2), "sl": round(float(sl),2), "tp1": round(float(tp1),2),
            "tp2": round(float(tp2),2), "risk_usd": 1.50}

MODULES = {
    "structure": module_structure, "liquidity": module_liquidity, "psych": module_psych,
    "order_flow": module_order_flow, "fvg": module_fvg, "true_open": module_true_open, "quarterly": module_quarterly,
}

def run_round_one(tf):
    return {name: {m: fn(df) for m, fn in MODULES.items()} for name, df in tf.items()}

def build_narrative(tf_name, modules, threshold=VALID_THRESHOLD):
    total_modules = len(modules)
    validated = {name: m for name, m in modules.items() if m["confidence"] >= threshold}
    if not validated:
        return {"story": "No module has reached the validation threshold yet.", "net_bias": 0.0,
                "confidence": 0.0, "avg_confidence": 0.0, "evidence_density": 0.0,
                "label": "neutral/mixed", "validated_count": 0, "total_modules": total_modules}
    weighted_bias = sum(m["bias"] * m["confidence"] for m in validated.values())
    weight_total = sum(m["confidence"] for m in validated.values())
    net_bias = weighted_bias / weight_total
    # avg_confidence = mean confidence of validated modules only (evidence QUALITY, separate from direction)
    avg_confidence = round(weight_total / len(validated), 1)
    # evidence_density = how much of the module stack actually contributed vs. sitting below threshold
    evidence_density = round(len(validated) / total_modules, 3)
    lines = [f"{name}: {m['conclusion']}" for name, m in validated.items()]
    story = " | ".join(lines)
    label = "bullish" if net_bias > 0.15 else "bearish" if net_bias < -0.15 else "neutral/mixed"
    return {"story": story, "net_bias": round(net_bias, 2), "confidence": avg_confidence,
            "avg_confidence": avg_confidence, "evidence_density": evidence_density,
            "label": label, "validated_count": len(validated), "total_modules": total_modules}

def compute_global(narratives, weights=TF_WEIGHTS, stale=None):
    """
    Confidence is now four independent factors, not just directional agreement:
      - agreement:   fraction of TF weight whose narrative label matches the overall side
      - avg_conf:     weighted average of each TF's validated-module confidence (evidence QUALITY)
      - density:      weighted average of evidence density (how much of the stack actually fired)
      - freshness:    multiplier penalizing stale/cached timeframes (applied last)
    Unanimous weak signals no longer saturate confidence, because avg_conf and density
    stay low even when agreement is 100%.
    """
    weighted_bias_sum, weight_total, weight_norm = 0.0, 0.0, 0.0
    for tf, n in narratives.items():
        w = weights.get(tf, 1)
        weighted_bias_sum += n["net_bias"] * n["confidence"] * w
        weight_total += n["confidence"] * w
        weight_norm += w
    combined_bias = weighted_bias_sum / weight_total if weight_total else 0.0
    side = 1 if combined_bias > 0.05 else (-1 if combined_bias < -0.05 else 0)

    agreement_weighted, avgconf_weighted, density_weighted = 0.0, 0.0, 0.0
    for tf, n in narratives.items():
        w = weights.get(tf, 1)
        n_side = 1 if n["label"] == "bullish" else (-1 if n["label"] == "bearish" else 0)
        if (side != 0 and n_side == side) or (side == 0 and n_side == 0):
            agreement_weighted += w
        avgconf_weighted += n.get("avg_confidence", n["confidence"]) * w
        density_weighted += n.get("evidence_density", 0.0) * w

    agreement_score = (agreement_weighted / weight_norm) if weight_norm else 0.0   # 0-1
    avg_module_conf = (avgconf_weighted / weight_norm) if weight_norm else 0.0     # 0-100
    evidence_density = (density_weighted / weight_norm) if weight_norm else 0.0    # 0-1

    base_confidence = (CONF_WEIGHTS["agreement"] * agreement_score * 100
                        + CONF_WEIGHTS["avg_conf"] * avg_module_conf
                        + CONF_WEIGHTS["density"] * evidence_density * 100)

    stale = stale or {}
    stale_count = sum(1 for v in stale.values() if v)
    freshness_multiplier = FRESHNESS_MULTIPLIER.get(stale_count, 0.80)

    confidence = round(base_confidence * freshness_multiplier, 1)
    verdict = "Bullish evidence stronger" if side == 1 else "Bearish evidence stronger" if side == -1 else "Evidence mixed — no clear edge"
    return {"side": side, "confidence": confidence, "verdict": verdict, "combined_bias": round(combined_bias, 3),
            "agreement_score": round(agreement_score, 2), "avg_module_conf": round(avg_module_conf, 1),
            "evidence_density": round(evidence_density, 2), "freshness_multiplier": freshness_multiplier}

def collect_debate_points(round_one, threshold=VALID_THRESHOLD):
    bull_pts, bear_pts = [], []
    for tf, modules in round_one.items():
        for name, m in modules.items():
            if m["confidence"] < threshold: continue
            tag = f"[{tf}/{name}]"
            if m["bias"] > 0: bull_pts.append(f"{tag} {m['conclusion']}")
            elif m["bias"] < 0: bear_pts.append(f"{tag} {m['conclusion']}")
    return bull_pts, bear_pts

def m1_confirmation(round_one):
    m1 = round_one.get("M1", {})
    swept = m1["liquidity"]["bias"] != 0
    event = m1["structure"]["evidence"]
    has_bos = "BOS" in event or "CHOCH" in event
    return bool(swept and has_bos), swept, event

def determine_state(global_result, confirmed, narratives):
    d1_label = narratives.get("D1", {}).get("label", "neutral/mixed")
    conf = global_result["confidence"]
    if conf < 60:
        return "WAITING", "NO TRADE", "Global confidence inconclusive — insufficient evidence either way."
    if conf < 75:
        return "WATCHLIST", "WATCHLIST", "Evidence building but not yet decisive."
    if not confirmed:
        return "CONFIRMATION", "WATCHLIST", "Higher-timeframe case is strong, waiting on M1 liquidity sweep + BOS/CHOCH confirmation."
    if global_result["side"] == 1 and d1_label == "bullish":
        return "EXECUTE", "EXECUTE BUY", "Full stack aligned: strong bullish global confidence, M1 sweep + structure break confirmed, D1 narrative supports."
    if global_result["side"] == -1 and d1_label == "bearish":
        return "EXECUTE", "EXECUTE SELL", "Full stack aligned: strong bearish global confidence, M1 sweep + structure break confirmed, D1 narrative supports."
    return "WATCHLIST", "WATCHLIST", "M1 confirmed but direction disagrees with D1 narrative — waiting for alignment."

def load_journal():
    if os.path.exists(JOURNAL_PATH):
        with open(JOURNAL_PATH) as f:
            try: return json.load(f)
            except: return []
    return []

def recall_similar(journal, m1_event):
    if not m1_event: return "No comparable M1 event to recall."
    key = "BOS" if "BOS" in m1_event else ("CHOCH" if "CHOCH" in m1_event else None)
    if not key: return "No comparable M1 event to recall."
    matches = [j for j in journal if j.get("type") == "trade_exit" and key in (j.get("entry_event") or "")]
    if not matches: return f"No closed trades yet with a {key} entry — not enough history to judge this pattern."
    wins = sum(1 for m in matches if m.get("outcome") == "TP")
    return f"Seen {len(matches)} past trades entered on {key}: {wins} hit target, {len(matches)-wins} stopped out."

def journal_entry(record):
    data = load_journal()
    data.append(record)
    with open(JOURNAL_PATH, "w") as f:
        json.dump(data, f, indent=2, default=str)
    _supabase_push("bstm_journal", {"entry": json.loads(json.dumps(record, default=str))})

def load_state():
    if os.path.exists(STATE_PATH):
        with open(STATE_PATH) as f:
            try: return json.load(f)
            except: return {}
    return {}

def save_state(state):
    with open(STATE_PATH, "w") as f:
        json.dump(state, f, indent=2, default=str)
    _supabase_push("bstm_state", {"id": 1, "state": json.loads(json.dumps(state, default=str))}, upsert_conflict="id")

def notify(title, message):
    # Non-blocking: fire-and-forget so a slow/hung termux-notification call
    # can never stall or KeyboardInterrupt the analysis loop again.
    try:
        subprocess.Popen(
            ["termux-notification", "--title", title, "--content", message, "--priority", "high"],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
    except Exception:
        pass

def manage_open_trade(state, current_price):
    trade = state.get("open_trade")
    if not trade: return None
    hit = None
    if trade["direction"] == 1:
        if current_price <= trade["sl"]: hit = "SL"
        elif current_price >= trade["tp1"]: hit = "TP"
    else:
        if current_price >= trade["sl"]: hit = "SL"
        elif current_price <= trade["tp1"]: hit = "TP"
    if hit:
        lesson = ("Stopped out — reassess whether confirmation was genuinely complete before entry." if hit == "SL"
                   else "Target reached — confirmation sequence validated on this setup.")
        exit_record = {"type": "trade_exit", "timestamp": datetime.now(timezone.utc).isoformat(),
                        "direction": trade["direction"], "entry": trade["entry"], "exit_price": current_price,
                        "outcome": hit, "entry_event": trade.get("entry_event"), "lesson": lesson}
        journal_entry(exit_record)
        notify(f"BSTM-X: Trade closed ({hit})", lesson)
        state["open_trade"] = None
        return exit_record
    return None

def main():
    tf, stale = get_timeframes()
    round_one = run_round_one(tf)
    narratives = {name: build_narrative(name, mods) for name, mods in round_one.items()}
    global_result = compute_global(narratives, stale=stale)
    bull_pts, bear_pts = collect_debate_points(round_one)
    confirmed, swept, m1_event = m1_confirmation(round_one)
    state_name, decision, reason = determine_state(global_result, confirmed, narratives)

    direction = 1 if "BUY" in decision else (-1 if "SELL" in decision else 0)
    price_df = tf.get("M1", tf.get("M15", pd.DataFrame()))
    risk = module_risk(price_df, direction)
    current_price = price_df["close"].iloc[-1] if not price_df.empty else None

    journal = load_journal()
    recall = recall_similar(journal, m1_event)

    print("=" * 60)
    print(f"BSTM-X | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | STATE: {state_name}")
    if any(stale.values()):
        stale_list = [k for k, v in stale.items() if v]
        print(f"[NOTE] Using cached data for: {', '.join(stale_list)} (live fetch failed this cycle)")
    for name, n in narratives.items():
        print(f"\n[{name} NARRATIVE] ({n['label']}, conf {n['confidence']}%, {n['validated_count']}/{n['total_modules']} validated modules)\n  {n['story']}")
    print("\n--- DEBATE (evidence, threshold >= 40% confidence) ---")
    print("Bullish:")
    for p in bull_pts[:6]: print(f"  + {p}")
    print("Bearish:")
    for p in bear_pts[:6]: print(f"  - {p}")
    print(f"\nGLOBAL VERDICT: {global_result['verdict']} (unified confidence {global_result['confidence']}%)")
    print(f"  agreement={global_result['agreement_score']} avg_module_conf={global_result['avg_module_conf']} "
          f"evidence_density={global_result['evidence_density']} freshness_x={global_result['freshness_multiplier']}")
    print(f"M1 CONFIRMATION: {'YES' if confirmed else 'NO'} ({m1_event})")
    print(f"\nDECISION: {decision}")
    print(f"REASON: {reason}")
    print(f"MEMORY RECALL: {recall}")
    if direction != 0 and risk:
        print(f"Entry {risk['entry']} SL {risk['sl']} TP1 {risk['tp1']} TP2 {risk['tp2']}")
    print("=" * 60)

    record = {"type": "analysis", "timestamp": datetime.now(timezone.utc).isoformat(),
               "state": state_name, "decision": decision, "reason": reason, "stale_data": stale,
               "global": global_result, "narratives": narratives, "recall": recall,
               "risk": risk, "round_one": round_one}
    journal_entry(record)

    state = load_state()
    if current_price is not None:
        manage_open_trade(state, current_price)

    if decision in ("EXECUTE BUY", "EXECUTE SELL") and not state.get("open_trade"):
        state["open_trade"] = {"direction": direction, "entry": risk["entry"], "sl": risk["sl"],
                                 "tp1": risk["tp1"], "entry_event": m1_event,
                                 "opened_at": datetime.now(timezone.utc).isoformat()}
        notify(f"BSTM-X: {decision}", reason[:150])

    if state.get("last_decision") != decision and decision == "WATCHLIST":
        notify("BSTM-X: WATCHLIST", reason[:150])

    state["last_decision"] = decision
    save_state(state)

if __name__ == "__main__":
    main()

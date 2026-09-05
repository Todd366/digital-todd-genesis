"""
Patch 013 -- compact packet_text, the second overflow contributor.

Patch 012 fixed most of the context overflow found live-testing
patch 011, but a worst-case trading-intent general-chat query
still measured 69 tokens over budget (context_size=768 minus 80
for generation = 688 available, prompt came to ~757).

packet_text (only added when the cognitive workspace classifies
intent=="trading_intelligence" -- separate from the trading_request
keyword gate patch 006 added; this is the general-chat path
picking up a trading-flavored query) measured ~172 tokens alone.
Compacting it the same way as patch 012 -- same instructions,
tighter phrasing -- to close the remaining gap with margin.

Run from repo root:
    python3 patch_013_compact_packet_text.py

Idempotent: safe to re-run.
"""

import pathlib
import sys
import py_compile

TARGET = pathlib.Path("runtime/conversation/engine.py")

if not TARGET.exists():
    print(f"ERROR: {TARGET} not found. Run this from the repo root "
          f"(~/digital-todd-genesis).")
    sys.exit(1)

content = TARGET.read_text()

old = '''        packet_text = f"""

DIGITAL TODD INTERNAL COGNITIVE STATE

You already analysed this request internally.

Market:
Symbol: {market.get("symbol")}
Signal: {market.get("signal")}
Bias: {market.get("bias")}
Confidence: {market.get("confidence")}%
Current price: {market.get("price")}

Reasoning confidence:
{cognitive_packet.get("reasoning", {}).get("confidence")}

Required response:
Explain the analysis using the internal intelligence above.

Important:
The internal modules have already completed analysis.
The user does not need to provide additional market data.
Never say information is missing if the cognitive state contains analysis.
Do not contradict the market_summary.
Answer as Digital Todd Genesis presenting its own analysis.

Give:
1. Current market condition.
2. Signal and confidence.
3. Reasoning behind the signal.
4. Risk considerations.

"""'''

new = '''        packet_text = (
            "\\n\\nINTERNAL COGNITIVE STATE (already analysed -- "
            "don't ask the user for more market data or say info "
            "is missing):\\n"
            f"Symbol {market.get('symbol')}, signal "
            f"{market.get('signal')}, bias {market.get('bias')}, "
            f"confidence {market.get('confidence')}%, price "
            f"{market.get('price')}. Reasoning confidence: "
            f"{cognitive_packet.get('reasoning', {}).get('confidence')}.\\n"
            "Answer as Digital Todd Genesis: state the market "
            "condition, the signal and confidence, the reasoning "
            "behind it, and risk considerations. Don't contradict "
            "the numbers above.\\n\\n"
        )'''

if "INTERNAL COGNITIVE STATE (already analysed" in content:
    print("SKIP: packet_text already compacted.")
elif content.count(old) == 1:
    content = content.replace(old, new, 1)
    TARGET.write_text(content)
    print("OK: compacted packet_text.")
else:
    print("ERROR: packet_text anchor not found or not unique "
          "(file may already differ). Aborting -- no changes written.")
    sys.exit(1)

try:
    py_compile.compile(str(TARGET), doraise=True)
    print("OK: engine.py compiles cleanly after patch.")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR after patch:")
    print(e)
    sys.exit(1)

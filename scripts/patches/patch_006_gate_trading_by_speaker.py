"""
Patch 006 — gate live trading responses behind speaker identity.

Bug: answer() routes any message containing a trading keyword
("gold", "signal", "entry", "stop loss", etc.) straight into
self.trading_response(message), which returns full BSTM-X
analysis including entry/stop-loss/take-profit numbers -- with
zero check on who's asking. Patch 001 fixed this class of bug for
the greeting fast-path; this closes the same gap for trading,
which is higher-stakes than a greeting.

Fix: if the speaker isn't Todd, return a short, honest
SIGNAL_ONLY-mode confirmation instead of the live trade plan.
Todd still gets the full pipeline, unchanged.

Depends on patch 001 (_speaker_is_todd / _speaker_name helpers on
ConversationEngine). Run patch 001 first if you haven't.

Run from repo root:
    python3 patch_006_gate_trading_by_speaker.py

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

if "_speaker_is_todd" not in content:
    print("ERROR: _speaker_is_todd() helper not found. "
          "Run patch_001_speaker_aware_fastpath.py first.")
    sys.exit(1)

old = '''        if trading_request:

            return self.trading_response(
                message
            )'''

new = '''        if trading_request:

            if self._speaker_is_todd():
                return self.trading_response(
                    message
                )

            return (
                "Live trade detail (entry, stop loss, take profit) "
                "is reserved for Todd. I can confirm BSTM-X is "
                "running in SIGNAL_ONLY mode -- no order execution "
                "happens through this system regardless of who's "
                "asking."
            )'''

if 'is reserved for Todd' in content:
    print("SKIP: trading response already speaker-gated.")
elif content.count(old) == 1:
    content = content.replace(old, new, 1)
    TARGET.write_text(content)
    print("OK: gated live trading responses behind speaker check.")
else:
    print("ERROR: trading_request anchor not found or not unique "
          "(file may already differ). Aborting -- no changes written.")
    sys.exit(1)

try:
    py_compile.compile(str(TARGET), doraise=True)
    print("OK: engine.py compiles cleanly after patch.")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR after patch:")
    print(e)
    sys.exit(1)

print()
print("Verify with:")
print('  python3 -m interfaces.cli.digital_todd --user Guest')
print('  (type: gold signal)  -> should NOT show entry/stop/target numbers')
print('  python3 -m interfaces.cli.digital_todd --user Todd')
print('  (type: gold signal)  -> should show full BSTM-X analysis, unchanged')

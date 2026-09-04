"""
Patch 004 — shrink context_size to reduce llama-server RAM
footprint on a memory-constrained device.

Evidence from live diagnostics on Todd's phone:
- 3.6GB total RAM, only ~870-960MB "available" even with
  llama-server killed and nothing extra running.
- With context_size=1536, live inference measured at
  0.036 tokens/sec (27s/token) -- consistent with the KV cache +
  weights not comfortably fitting in available RAM, forcing
  constant mmap page eviction/refault against swap.

KV cache memory scales with context_size. Halving it directly
cuts that pressure. 768 tokens is still enough for a system
prompt + a few turns of conversation for this use case.

This only changes context_size. Nothing else in model_bridge.py
is touched.

Run from repo root:
    python3 patch_004_shrink_context.py

Idempotent: safe to re-run.
"""

import pathlib
import sys
import py_compile

TARGET = pathlib.Path("core/intelligence/model_bridge.py")

if not TARGET.exists():
    print(f"ERROR: {TARGET} not found. Run this from the repo root "
          f"(~/digital-todd-genesis).")
    sys.exit(1)

content = TARGET.read_text()

old = "        self.context_size = 1536"
new = "        self.context_size = 768"

if "self.context_size = 768" in content:
    print("SKIP: context_size already 768.")
elif content.count(old) == 1:
    content = content.replace(old, new, 1)
    TARGET.write_text(content)
    print("OK: context_size 1536 -> 768.")
else:
    print("ERROR: context_size anchor not found or not unique "
          "(file may already differ). Aborting -- no changes written.")
    sys.exit(1)

try:
    py_compile.compile(str(TARGET), doraise=True)
    print("OK: model_bridge.py compiles cleanly after patch.")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR after patch:")
    print(e)
    sys.exit(1)

print()
print("IMPORTANT: any already-running llama-server was started with")
print("the OLD -c 1536 flag baked into its process args. This patch")
print("only takes effect on the NEXT server start. Kill any running")
print("server first:")
print("  pkill -9 -f llama-server")

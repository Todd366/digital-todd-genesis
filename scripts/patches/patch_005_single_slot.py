"""
Patch 005 — force llama-server to a single inference slot.

Evidence from ~/llama_server.log on Todd's phone:

    load_model: initializing, n_slots = 4, n_ctx_slot = 768, kv_unified = 'true'

llama-server defaults to 4 parallel slots when --parallel isn't
specified. Each slot gets its own KV cache sized to context_size,
so this was allocating KV cache for 4x768 tokens of context even
though Digital Todd only ever serves one conversation at a time.
On a device with ~1.1GB available RAM at clean boot, that's very
likely a meaningful chunk of the memory pressure causing swap
thrashing.

Fix: pass "-np", "1" (--parallel 1) so llama-server allocates
exactly one slot's worth of KV cache. Combined with patch 004's
context_size=768, footprint should now be ~1/4 of what the
original 1536-context/4-slot config was using.

Run from repo root:
    python3 patch_005_single_slot.py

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

old = '''        command = [
            self.llama_server,
            "-m", self.model_path,
            "-c", str(self.context_size),
            "-t", str(self.threads),
            "--port", str(self.server_port),
        ]'''

new = '''        command = [
            self.llama_server,
            "-m", self.model_path,
            "-c", str(self.context_size),
            "-t", str(self.threads),
            "-np", "1",
            "--port", str(self.server_port),
        ]'''

if '"-np", "1"' in content:
    print("SKIP: -np 1 already present.")
elif content.count(old) == 1:
    content = content.replace(old, new, 1)
    TARGET.write_text(content)
    print("OK: added -np 1 (single inference slot) to server command.")
else:
    print("ERROR: command-list anchor not found or not unique "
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
print("Any already-running server was started with the old 4-slot")
print("config baked into its process args. Kill it before retesting:")
print("  pkill -9 -f llama-server")

import importlib

modules = [
    "core.cognitive_ledger",
    "core.cognitive_state",
    "core.persistent_memory",
    "core.knowledge_graph",
    "core.knowledge_library",
]

print("=" * 70)
print("DIGITAL TODD MODULE LOCATION AUDIT")
print("=" * 70)

for name in modules:
    try:
        mod = importlib.import_module(name)
        print(f"[PASS] {name}")
        print(f"       {getattr(mod, '__file__', '<built-in>')}")
    except Exception as e:
        print(f"[FAIL] {name}")
        print(f"       {e}")

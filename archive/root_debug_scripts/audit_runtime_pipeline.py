#!/usr/bin/env python3
"""
Digital Todd Runtime Pipeline Audit
"""

import importlib
import inspect

MODULES = [
    ("Conversation Engine", "runtime.conversation.engine"),
    ("Adaptive Orchestrator", "core.cognitive_os.adaptive_orchestrator"),
    ("Semantic Orchestrator", "core.cognitive_os.semantic_orchestrator"),
    ("Grounded Orchestrator", "core.cognitive_os.grounded_orchestrator"),
    ("Response Intelligence", "core.communication.response_intelligence"),
    ("Response Synthesizer", "core.conversation.response_synthesizer"),
    ("Communication Manager", "core.communication.communication_manager"),
    ("Language Engine", "core.communication.language_engine"),
    ("Metacognition", "core.metacognition.monitor"),
    ("Learning", "core.learning.adaptive_learning"),
    ("Knowledge Graph", "core.knowledge_graph"),
    ("Knowledge Library", "core.knowledge_library"),
    ("Cognitive Ledger", "core.cognitive_ledger"),
    ("Persistent Memory", "core.memory.persistent_memory"),
]

print("=" * 70)
print("DIGITAL TODD RUNTIME PIPELINE AUDIT")
print("=" * 70)

loaded = {}

for name, module_name in MODULES:
    try:
        module = importlib.import_module(module_name)
        loaded[module_name] = module

        classes = [
            obj_name for obj_name, obj in inspect.getmembers(module, inspect.isclass)
            if obj.__module__.startswith(module_name)
        ]

        print(f"[PASS] {name}")
        print(f"       Module : {module_name}")
        print(f"       File   : {module.__file__}")
        print(f"       Classes: {len(classes)}")

        if classes:
            print("       " + ", ".join(classes))

    except Exception as e:
        print(f"[FAIL] {name}")
        print(f"       {e}")

print()
print("=" * 70)
print("PIPELINE SUMMARY")
print("=" * 70)

expected = len(MODULES)
loaded_count = len(loaded)

print(f"Modules Loaded : {loaded_count}/{expected}")

if loaded_count == expected:
    print("Runtime imports appear healthy.")
else:
    print("Some modules failed to load.")

print()
print("Next step: trace an actual conversation request through the pipeline.")

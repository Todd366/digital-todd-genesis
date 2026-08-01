#!/usr/bin/env python3

"""
Digital Todd Message Flow Diagnostic
Traces a single message through available cognitive layers.
"""

import importlib
import inspect
import traceback


TEST_MESSAGE = "Can I trade gold now?"


def find_classes(module_name):
    try:
        module = importlib.import_module(module_name)
        return [
            obj for _, obj in inspect.getmembers(module, inspect.isclass)
            if obj.__module__.startswith(module_name)
        ]
    except Exception:
        return []


def inspect_module(label, module_name):
    print("\n" + "-" * 60)
    print(label)
    print("-" * 60)

    try:
        module = importlib.import_module(module_name)
        print("[PASS] Loaded")
        print("Path:", module.__file__)

        classes = find_classes(module_name)

        for cls in classes:
            print("Class:", cls.__name__)

            methods = [
                m for m in dir(cls)
                if not m.startswith("_")
                and callable(getattr(cls, m, None))
            ]

            if methods:
                print("Methods:", ", ".join(methods[:15]))

    except Exception as e:
        print("[FAIL]", e)


print("=" * 70)
print("DIGITAL TODD MESSAGE FLOW AUDIT")
print("=" * 70)

print("\nTEST INPUT:")
print(TEST_MESSAGE)

modules = [
    ("Conversation Engine",
     "runtime.conversation.engine"),

    ("Adaptive Orchestrator",
     "core.cognitive_os.adaptive_orchestrator"),

    ("Semantic Orchestrator",
     "core.cognitive_os.semantic_orchestrator"),

    ("Response Intelligence",
     "core.communication.response_intelligence"),

    ("Response Synthesizer",
     "core.conversation.response_synthesizer"),

    ("Language Engine",
     "core.communication.language_engine"),

    ("Persistent Memory",
     "core.memory.persistent_memory"),
]

for label, module in modules:
    inspect_module(label, module)


print("\n" + "=" * 70)
print("SEARCHING FOR MESSAGE HANDLERS")
print("=" * 70)

for label, module_name in modules:
    try:
        classes = find_classes(module_name)

        for cls in classes:
            for method in dir(cls):
                lower = method.lower()

                if any(
                    word in lower
                    for word in [
                        "process",
                        "respond",
                        "generate",
                        "synth",
                        "handle",
                        "chat",
                        "message"
                    ]
                ):
                    print(
                        f"{cls.__name__}.{method}"
                    )

    except Exception:
        traceback.print_exc()


print("\n" + "=" * 70)
print("AUDIT COMPLETE")
print("=" * 70)


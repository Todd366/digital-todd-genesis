import importlib


modules = [
    "runtime.conversation.engine",
    "core.cognitive_os.adaptive_orchestrator",
    "core.cognitive_os.semantic_orchestrator",
    "core.conversation.response_synthesizer",
    "core.communication.response_intelligence",
    "core.communication.language_engine",
    "core.memory.persistent_memory",
    "core.knowledge_graph",
    "core.knowledge_library",
    "core.learning.adaptive_learning",
    "core.metacognition.monitor",
    "core.self_correction.correction_engine",
    "core.intelligence.model_bridge",
]


print("="*70)
print("DIGITAL TODD MODEL CONNECTION AUDIT")
print("="*70)


for module in modules:

    try:
        importlib.import_module(module)

        print("[PASS]", module)

    except Exception as e:

        print("[FAIL]", module)
        print("       ", e)


print("="*70)
print("AUDIT COMPLETE")
print("="*70)

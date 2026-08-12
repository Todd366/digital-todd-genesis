from pathlib import Path

REQUIRED = {
    "Conversation": [
        "runtime/conversation/engine.py",
        "core/conversation/conversation_manager.py",
        "core/conversation/response_synthesizer.py",
    ],
    "Cognitive OS": [
        "core/cognitive_os/adaptive_orchestrator.py",
        "core/cognitive_os/semantic_orchestrator.py",
        "core/cognitive_os/grounded_orchestrator.py",
    ],
    "Memory": [
        "core/cognitive_ledger.py",
        "core/cognitive_state.py",
        "core/persistent_memory.py",
    ],
    "Knowledge": [
        "core/knowledge_graph.py",
        "core/knowledge_library.py",
    ],
    "Learning": [
        "core/learning/adaptive_learning.py",
        "core/metacognition/monitor.py",
        "core/self_correction/correction_engine.py",
    ],
    "Communication": [
        "core/communication/communication_manager.py",
        "core/communication/language_engine.py",
        "core/communication/explanation_engine.py",
        "core/communication/response_intelligence.py",
    ],
    "Todd": [
        "core/todd/todd_core.py",
        "core/intelligence/todd_brain.py",
        "core/cognition/cognitive_loop.py",
    ],
}

print("=" * 70)
print("DIGITAL TODD PROJECT FILE AUDIT")
print("=" * 70)

missing = []

for section, files in REQUIRED.items():
    print(f"\n[{section}]")
    for filename in files:
        if Path(filename).exists():
            print(f"  [PASS] {filename}")
        else:
            print(f"  [FAIL] {filename}")
            missing.append(filename)

print("\n" + "=" * 70)

if missing:
    print(f"Missing files: {len(missing)}")
else:
    print("All required files are present.")

print("=" * 70)

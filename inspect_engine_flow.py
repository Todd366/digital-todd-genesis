import inspect
from runtime.conversation.engine import ConversationEngine

print("=" * 70)
print("DIGITAL TODD ENGINE FLOW INSPECTION")
print("=" * 70)

for method_name in [
    "answer",
    "cognitive_response",
    "remember_conversation",
    "search_memory",
    "search_states"
]:
    print("\n" + "-" * 60)
    print("METHOD:", method_name)
    print("-" * 60)

    try:
        method = getattr(ConversationEngine, method_name)

        source = inspect.getsource(method)

        print(source)

    except Exception as e:
        print("ERROR:", e)

print("\nDONE")

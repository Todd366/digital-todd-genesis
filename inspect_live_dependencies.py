import inspect

from core.intelligence.model_bridge import ModelBridge
from core.intelligence.cognitive_router import CognitiveRouter
from core.intelligence.trading_intelligence import TradingIntelligence


def inspect_class(label, cls):
    print("=" * 70)
    print(label)
    print("=" * 70)

    print("\nCLASS:")
    print(cls)

    print("\nCONSTRUCTOR:")
    try:
        print(inspect.signature(cls))
    except Exception as e:
        print("ERROR:", e)

    print("\nMETHODS:")
    for name, member in inspect.getmembers(cls, predicate=inspect.isfunction):
        if not name.startswith("__"):
            try:
                print(f"  {name}{inspect.signature(member)}")
            except Exception:
                print(f"  {name}")

    print("\nSOURCE:")
    try:
        print(inspect.getsource(cls))
    except Exception as e:
        print("SOURCE ERROR:", e)

    print()


inspect_class(
    "MODEL BRIDGE",
    ModelBridge
)

inspect_class(
    "COGNITIVE ROUTER",
    CognitiveRouter
)

inspect_class(
    "TRADING INTELLIGENCE",
    TradingIntelligence
)

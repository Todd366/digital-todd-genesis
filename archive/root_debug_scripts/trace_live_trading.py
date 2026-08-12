import sys
import traceback
from functools import wraps

print("=" * 90)
print("DIGITAL TODD — LIVE TRADING RUNTIME TRACE")
print("=" * 90)

TRACE_METHODS = {
    "answer",
    "trading_response",
    "cognitive_response",
    "analyse",
    "analyze",
    "evaluate",
    "decide",
    "report",
    "analyse_market",
    "explain_market",
    "respond",
    "generate",
    "synthesize",
    "format",
    "fetch",
    "load",
    "save",
    "calculate",
    "validate",
    "build_model_prompt",
    "remember_conversation",
    "search_memory",
    "search_states",
    "debate",
}

call_depth = 0
events = []


def trace_call(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        global call_depth

        module = getattr(func, "__module__", "")
        name = getattr(func, "__name__", repr(func))

        indent = "  " * call_depth

        events.append({
            "depth": call_depth,
            "module": module,
            "function": name,
        })

        print(
            f"{indent}→ ENTER "
            f"{module}.{name}"
        )

        call_depth += 1

        try:
            result = func(*args, **kwargs)

            call_depth -= 1

            print(
                f"{indent}← EXIT  "
                f"{module}.{name} "
                f"[return={type(result).__name__}]"
            )

            return result

        except Exception as exc:
            call_depth -= 1

            print(
                f"{indent}!! ERROR "
                f"{module}.{name} "
                f"[{type(exc).__name__}: {exc}]"
            )

            raise

    return wrapper


def instrument_module(module):
    print()
    print(
        f"[INSTRUMENTING MODULE] "
        f"{module.__name__}"
    )

    for name in dir(module):

        try:
            obj = getattr(module, name)
        except Exception:
            continue

        if not isinstance(obj, type):
            continue

        cls = obj

        for method_name in TRACE_METHODS:

            if not hasattr(cls, method_name):
                continue

            try:
                original = getattr(cls, method_name)

                if getattr(original, "_runtime_traced", False):
                    continue

                wrapped = trace_call(original)
                wrapped._runtime_traced = True

                setattr(cls, method_name, wrapped)

                print(
                    f"[INSTRUMENTED] "
                    f"{cls.__module__}."
                    f"{cls.__name__}."
                    f"{method_name}"
                )

            except Exception:
                pass


# ============================================================
# LOAD PRIMARY CONVERSATION RUNTIME
# ============================================================

print()
print("[1] Loading runtime conversation engine")

try:
    import runtime.conversation.engine as conversation_engine

    print(
        "[OK] runtime.conversation.engine loaded"
    )

except Exception:
    traceback.print_exc()
    sys.exit(1)


# ============================================================
# LOAD TRADING MODULES
# ============================================================

print()
print("[2] Loading trading modules")

modules = []

module_names = [
    "core.intelligence.trading_intelligence",
    "core.decision.trading_brain",
    "core.trading.bstm_module_adapter",
    "core.trading.digital_todd_trading_intelligence",
    "core.trading.trading_conversation",
    "core.trading.trading_conversation_engine",
    "engines.bstm_x.bstm_engine",
    "engines.bstm_x.core.bstm_engine",
    "engines.bstm_x.core.analysis_modules",
    "engines.bstm_x.core.data_engine",
    "engines.bstm_x.core.decision_engine",
    "engines.bstm_x.core.digital_todd_trading",
    "engines.bstm_x.core.reasoning",
    "engines.bstm_x.core.risk_engine",
    "engines.bstm_x.core.validation_engine",
    "digital_todd.trading.bstm_adapter",
]

for module_name in module_names:

    try:
        module = __import__(
            module_name,
            fromlist=["*"]
        )

        modules.append(module)

        print(
            f"[OK] {module_name}"
        )

    except Exception as exc:

        print(
            f"[FAIL] {module_name}: "
            f"{type(exc).__name__}: {exc}"
        )


# ============================================================
# INSTRUMENT ALL TRADING MODULES
# ============================================================

print()
print("[3] Instrumenting trading architecture")

instrument_module(conversation_engine)

for module in modules:
    instrument_module(module)


# ============================================================
# CREATE CONVERSATION ENGINE
# ============================================================

print()
print("[4] Creating ConversationEngine")

try:

    ConversationEngine = (
        conversation_engine.ConversationEngine
    )

    engine = ConversationEngine()

    print(
        "[OK] ConversationEngine instantiated"
    )

except Exception:
    traceback.print_exc()
    sys.exit(1)


# ============================================================
# CONTROLLED TRADING INPUT
# ============================================================

user_input = (
    "Analyze the current gold market using the "
    "BSTM trading system. Give me the current "
    "market bias, confirmation, risk, and final "
    "trade decision."
)

print()
print("=" * 90)
print("LIVE TRADING INPUT")
print("=" * 90)

print(user_input)

print()
print("=" * 90)
print("BEGIN LIVE TRADING EXECUTION")
print("=" * 90)


try:

    response = engine.answer(
        user_input
    )

    print()
    print("=" * 90)
    print("FINAL TRADING RESPONSE")
    print("=" * 90)

    print(response)

except Exception:

    print()
    print("=" * 90)
    print("TRADING RUNTIME ERROR")
    print("=" * 90)

    traceback.print_exc()


# ============================================================
# TRACE SUMMARY
# ============================================================

print()
print("=" * 90)
print("TRADING RUNTIME TRACE SUMMARY")
print("=" * 90)

print()
print(
    "TOTAL TRACE EVENTS:",
    len(events)
)

print()
print("EXECUTED CALL SEQUENCE")

for index, event in enumerate(events, 1):

    indent = "  " * event["depth"]

    print(
        f"{index:04d} "
        f"{indent}"
        f"{event['module']}."
        f"{event['function']}"
    )


# ============================================================
# MODULE PARTICIPATION SUMMARY
# ============================================================

print()
print("=" * 90)
print("MODULE PARTICIPATION SUMMARY")
print("=" * 90)

executed_modules = []

for event in events:

    module = event["module"]

    if module not in executed_modules:
        executed_modules.append(module)

for module in executed_modules:

    print(
        "[EXECUTED]",
        module
    )


print()
print("=" * 90)
print("END LIVE TRADING TRACE")
print("=" * 90)

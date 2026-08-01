import sys
import traceback
from functools import wraps

print("=" * 90)
print("DIGITAL TODD — LIVE CONVERSATION RUNTIME TRACE")
print("=" * 90)

# ------------------------------------------------------------
# TRACE CONFIGURATION
# ------------------------------------------------------------

TRACE_MODULE_PREFIXES = (
    "interfaces.",
    "runtime.",
    "core.",
    "digital_todd.",
    "engines.",
)

TRACE_METHODS = {
    "answer",
    "ask",
    "receive",
    "respond",
    "process",
    "think",
    "cycle",
    "generate",
    "synthesize",
    "format",
    "remember",
    "remember_conversation",
    "search_memory",
    "search_states",
    "build_model_prompt",
    "cognitive_response",
    "trading_response",
    "analyse",
    "analyze",
    "evaluate",
    "decide",
    "save",
    "store",
    "load",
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

        event = {
            "depth": call_depth,
            "module": module,
            "function": name,
        }

        events.append(event)

        print(
            f"{indent}→ ENTER "
            f"{module}.{name}"
        )

        call_depth += 1

        try:
            result = func(*args, **kwargs)

            call_depth -= 1

            result_type = type(result).__name__

            print(
                f"{indent}← EXIT  "
                f"{module}.{name} "
                f"[return={result_type}]"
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
    """
    Wrap selected methods on classes already loaded
    in the target module.
    """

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
                    f"{cls.__module__}.{cls.__name__}.{method_name}"
                )

            except Exception:
                pass


# ------------------------------------------------------------
# LOAD PRIMARY RUNTIME
# ------------------------------------------------------------

print()
print("[1] Loading runtime.conversation.engine")

try:
    import runtime.conversation.engine as conversation_engine

    print(
        "[OK] Loaded "
        "runtime.conversation.engine"
    )

except Exception as exc:

    print(
        "[FAIL] Could not load runtime conversation engine:"
    )

    traceback.print_exc()

    sys.exit(1)


# ------------------------------------------------------------
# INSTRUMENT RUNTIME MODULE
# ------------------------------------------------------------

print()
print("[2] Instrumenting runtime conversation classes")

instrument_module(conversation_engine)


# ------------------------------------------------------------
# SHOW AVAILABLE CLASSES
# ------------------------------------------------------------

print()
print("[3] Available runtime classes")

for name in dir(conversation_engine):

    try:
        obj = getattr(conversation_engine, name)

        if isinstance(obj, type):

            print(
                f"  CLASS "
                f"{obj.__module__}.{obj.__name__}"
            )

    except Exception:
        pass


# ------------------------------------------------------------
# CREATE CONVERSATION ENGINE
# ------------------------------------------------------------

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

    print(
        "TYPE:",
        type(engine)
    )

except Exception:

    print(
        "[FAIL] Could not instantiate "
        "ConversationEngine"
    )

    traceback.print_exc()

    sys.exit(1)


# ------------------------------------------------------------
# RUN CONTROLLED INPUT
# ------------------------------------------------------------

user_input = (
    "Hello Digital Todd. "
    "Who are you?"
)

print()
print("=" * 90)
print("LIVE INPUT")
print("=" * 90)

print(user_input)

print()
print("=" * 90)
print("BEGIN RUNTIME EXECUTION")
print("=" * 90)

try:

    response = engine.answer(
        user_input
    )

    print()
    print("=" * 90)
    print("FINAL RESPONSE")
    print("=" * 90)

    print(
        response
    )

except Exception:

    print()
    print("=" * 90)
    print("RUNTIME ERROR")
    print("=" * 90)

    traceback.print_exc()


# ------------------------------------------------------------
# TRACE SUMMARY
# ------------------------------------------------------------

print()
print("=" * 90)
print("RUNTIME TRACE SUMMARY")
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

print()
print("=" * 90)
print("END LIVE CONVERSATION TRACE")
print("=" * 90)

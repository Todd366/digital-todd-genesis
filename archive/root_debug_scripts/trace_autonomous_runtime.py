import sys
import traceback
from functools import wraps

print("=" * 90)
print("DIGITAL TODD — AUTONOMOUS / RESEARCH RUNTIME TRACE")
print("=" * 90)

TRACE_METHODS = {
    "run",
    "think",
    "process",
    "cycle",
    "heartbeat",
    "reflect",
    "learn",
    "correct",
    "self_critique",
    "evaluate_prediction",
    "improvement_plan",
    "improvement_priority",
    "market_intelligence",
    "trading_analysis",
    "system_status",
    "proposer",
    "critic",
    "evidence_check",
    "synthesize",
    "export",
    "debate",
    "analyse",
    "analyze",
    "evaluate",
    "decide",
    "respond",
    "retrieve_relevant_knowledge",
    "retrieve_library_knowledge",
    "attach_library_evidence",
    "synchronize_knowledge_library",
    "learn_adaptively",
    "detect_self_correction",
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

                original = getattr(
                    cls,
                    method_name
                )

                if getattr(
                    original,
                    "_runtime_traced",
                    False
                ):
                    continue

                wrapped = trace_call(
                    original
                )

                wrapped._runtime_traced = True

                setattr(
                    cls,
                    method_name,
                    wrapped
                )

                print(
                    f"[INSTRUMENTED] "
                    f"{cls.__module__}."
                    f"{cls.__name__}."
                    f"{method_name}"
                )

            except Exception:
                pass


# ============================================================
# LOAD AUTONOMOUS MODULES
# ============================================================

module_names = [

    "runtime.digital_todd_runtime",

    "runtime.autonomous_cycle.cycle",

    "runtime.research.research_loop",

    "runtime.self_dialogue.debate",

    "core.cognitive_os.adaptive_orchestrator",

    "core.cognitive_os.semantic_orchestrator",

    "core.cognitive_os.grounded_orchestrator",

    "core.reflection.reflection_manager",

    "core.metacognition.monitor",

    "core.self_model.persistent_self_model",

    "core.cognitive_state.manager",

    "core.cognitive_state.store",

    "core.cognitive_ledger.ledger",

    "core.cognitive_ledger.entries",

    "core.self_correction.correction_engine",

    "core.learning.adaptive_learning",

    "core.knowledge_library.library_runtime",

    "core.knowledge.graph.knowledge_graph",

    "core.reality.prediction_engine",

    "core.reality.prediction_evaluator",

    "core.reality.prediction_ledger",

    "core.reality.prediction_resolver",

    "core.reality.confidence_calibrator",

    "core.reality.system_health",

    "core.reality.meta_controller",

    "core.reality.improvement_engine",

    "core.reality.health_history",

]


print()
print("[1] Loading autonomous architecture")

modules = []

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
# INSTRUMENT
# ============================================================

print()
print("[2] Instrumenting autonomous architecture")

for module in modules:

    instrument_module(
        module
    )


# ============================================================
# RUN AUTONOMOUS RUNTIME
# ============================================================

print()
print("[3] Attempting autonomous runtime execution")


runtime_module = None

try:

    import runtime.digital_todd_runtime as runtime_module

    DigitalToddRuntime = (
        runtime_module.DigitalToddRuntime
    )

    runtime = DigitalToddRuntime()

    print(
        "[OK] DigitalToddRuntime instantiated"
    )

except Exception:

    print(
        "[FAIL] Could not instantiate "
        "DigitalToddRuntime"
    )

    traceback.print_exc()


# ============================================================
# CONTROLLED THINK
# ============================================================

if runtime_module is not None:

    print()
    print("=" * 90)
    print("CONTROLLED AUTONOMOUS THINK")
    print("=" * 90)

    try:

        result = runtime.think(
            "Review the current state of Digital Todd. "
            "Identify one weakness in the architecture, "
            "one uncertainty, and one concrete improvement "
            "that should be investigated."
        )

        print()
        print("THINK RESULT:")
        print(result)

    except Exception:

        print()
        print("THINK ERROR")

        traceback.print_exc()


# ============================================================
# TRACE SUMMARY
# ============================================================

print()
print("=" * 90)
print("AUTONOMOUS RUNTIME TRACE SUMMARY")
print("=" * 90)

print()
print(
    "TOTAL TRACE EVENTS:",
    len(events)
)

print()
print("EXECUTED CALL SEQUENCE")

for index, event in enumerate(
    events,
    1
):

    indent = (
        "  "
        * event["depth"]
    )

    print(
        f"{index:04d} "
        f"{indent}"
        f"{event['module']}."
        f"{event['function']}"
    )


# ============================================================
# EXECUTED MODULE SUMMARY
# ============================================================

print()
print("=" * 90)
print("EXECUTED MODULE SUMMARY")
print("=" * 90)

executed_modules = []

for event in events:

    module = event["module"]

    if module not in executed_modules:

        executed_modules.append(
            module
        )


for module in executed_modules:

    print(
        "[EXECUTED]",
        module
    )


print()
print("=" * 90)
print("END AUTONOMOUS RUNTIME TRACE")
print("=" * 90)

import inspect
import json
from core.cognitive_os.adaptive_orchestrator import AdaptiveGroundedOrchestrator


def pretty(value):
    try:
        print(
            json.dumps(
                value,
                indent=2,
                default=str
            )
        )
    except Exception:
        print(value)


print()
print("=" * 78)
print("DIGITAL TODD — ADAPTIVE ORCHESTRATOR RUNTIME INSPECTION")
print("=" * 78)

print()
print("CLASS:")
print(
    AdaptiveGroundedOrchestrator
)

print()
print("CONSTRUCTOR SIGNATURE:")
print(
    inspect.signature(
        AdaptiveGroundedOrchestrator
    )
)

print()
print("AVAILABLE METHODS:")

for name in dir(
    AdaptiveGroundedOrchestrator
):

    if name.startswith("_"):
        continue

    try:
        value = getattr(
            AdaptiveGroundedOrchestrator,
            name
        )

        if callable(value):
            try:
                signature = inspect.signature(
                    value
                )
            except Exception:
                signature = "(signature unavailable)"

            print(
                f"  - {name}{signature}"
            )

    except Exception:
        pass


print()
print("=" * 78)
print("INSTANTIATION TEST")
print("=" * 78)

try:

    orchestrator = (
        AdaptiveGroundedOrchestrator()
    )

    print(
        "[PASS] Orchestrator instantiated"
    )

    print()
    print("INSTANCE COMPONENTS:")

    for name in sorted(
        vars(orchestrator).keys()
    ):

        value = getattr(
            orchestrator,
            name
        )

        print(
            f"  - {name}: "
            f"{type(value).__name__}"
        )

except Exception as exc:

    print(
        "[FAIL] Orchestrator could not instantiate"
    )

    print(
        repr(exc)
    )

    raise SystemExit(1)


print()
print("=" * 78)
print("SINGLE COGNITIVE CYCLE TEST")
print("=" * 78)

test_message = (
    "Hello Digital Todd. "
    "I am Todd, and I want to understand who you are "
    "and what your current purpose is."
)

print()
print("TEST INPUT:")
print(
    test_message
)

print()
print("RUNNING CYCLE...")

try:

    result = orchestrator.cycle(
        test_message
    )

    print()
    print(
        "[PASS] Cognitive cycle completed"
    )

    print()
    print("RAW CYCLE RESULT:")

    pretty(
        result
    )

except Exception as exc:

    print()
    print(
        "[FAIL] Cognitive cycle failed"
    )

    print(
        type(exc).__name__,
        str(exc)
    )


print()
print("=" * 78)
print("RESPONSE METHOD TEST")
print("=" * 78)

try:

    if hasattr(
        orchestrator,
        "respond"
    ):

        response = orchestrator.respond(
            test_message
        )

        print(
            "[PASS] respond() executed"
        )

        print()
        print("RESPONSE RESULT:")

        pretty(
            response
        )

    else:

        print(
            "[MISSING] respond()"
        )

except Exception as exc:

    print(
        "[ERROR] respond() failed:"
    )

    print(
        type(exc).__name__,
        str(exc)
    )


print()
print("=" * 78)
print("ORCHESTRATOR INSPECTION COMPLETE")
print("=" * 78)

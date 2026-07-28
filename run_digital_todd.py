from core.cognitive_os.adaptive_orchestrator import (
    AdaptiveGroundedOrchestrator
)


def print_trace(trace):

    workspace = (
        trace[
            "workspace"
        ]
    )

    print()
    print("=" * 80)
    print("DIGITAL TODD — ADAPTIVE GROUNDED COGNITIVE TRACE")
    print("=" * 80)

    print()
    print("CYCLE:")
    print(
        trace[
            "cycle_id"
        ]
    )

    print()
    print("INPUT:")
    print(
        trace[
            "input"
        ]
    )

    print()
    print("INTENT:")
    print(
        trace[
            "intent"
        ]
    )

    print()
    print("ENTITIES:")

    for entity in workspace[
        "entities"
    ]:

        print(
            f"  - {entity['name']} "
            f"[{entity['type']}] "
            f"confidence="
            f"{entity['confidence']:.0%}"
        )

    print()
    print("CONCEPTS:")

    print(
        workspace[
            "concepts"
        ]
    )

    print()
    print("EVIDENCE COUNT:")

    print(
        len(
            workspace[
                "evidence"
            ]
        )
    )

    print()
    print("CONFIDENCE:")

    print(
        f"{workspace['confidence']:.0%}"
    )

    print()
    print("UNCERTAINTY:")

    print(
        f"{workspace['uncertainty']:.0%}"
    )

    print()
    print("HYPOTHESES:")

    for hypothesis in workspace[
        "hypotheses"
    ]:

        print(
            f"  - {hypothesis}"
        )

    print()
    print("INTERNAL QUESTIONS:")

    for question in workspace[
        "internal_questions"
    ]:

        print(
            f"  - {question}"
        )

    print()
    print("METACOGNITION:")

    print(
        trace[
            "metacognition"
        ]
    )

    print()
    print("ADAPTIVE LEARNING:")

    print(
        trace[
            "adaptive_learning"
        ]
    )

    print()
    print("SELF-CORRECTIONS:")

    print(
        trace[
            "self_corrections"
        ]
    )

    print()
    print("DIGITAL TODD:")

    print(
        trace[
            "response"
        ]
    )

    print()
    print("=" * 80)


def main():

    todd = (
        AdaptiveGroundedOrchestrator()
    )

    heartbeat = (
        todd.heartbeat()
    )

    print()
    print(
        "============================================================"
    )

    print(
        "DIGITAL TODD GENESIS v1.0"
    )

    print(
        "ADAPTIVE GROUNDED COGNITION ONLINE"
    )

    print(
        "============================================================"
    )

    print()
    print("IDENTITY:")

    print(
        heartbeat[
            "identity"
        ]
    )

    print()
    print("PREVIOUS CYCLES:")

    print(
        heartbeat[
            "cycles"
        ]
    )

    print()
    print("ADAPTIVE LEARNING:")

    print(
        heartbeat[
            "adaptive_learning"
        ]
    )

    print()
    print("SELF-CORRECTION:")

    print(
        heartbeat[
            "self_correction"
        ]
    )

    print()
    print("Commands:")

    print("  heartbeat")
    print("  knowledge")
    print("  entities")
    print("  learning")
    print("  corrections")
    print("  questions")
    print("  exit")

    while True:

        user_input = input(
            "\nYOU: "
        )

        command = (
            user_input
            .lower()
            .strip()
        )

        if command == "exit":

            print(
                "\nDigital Todd entering idle state."
            )

            break

        if command == "heartbeat":

            print()
            print(
                todd.heartbeat()
            )

            continue

        if command == "knowledge":

            print()
            print(
                "===== KNOWLEDGE GRAPH ====="
            )

            print()

            print(
                todd.graph.data
            )

            continue

        if command == "entities":

            print()
            print(
                "===== ENTITY REGISTRY ====="
            )

            print()

            for entity in (
                todd.entities.all()
            ):

                print(
                    entity
                )

            continue

        if command == "learning":

            print()
            print(
                "===== ADAPTIVE LEARNING ====="
            )

            print()

            print(
                todd.learning.state
            )

            continue

        if command == "corrections":

            print()
            print(
                "===== SELF-CORRECTIONS ====="
            )

            print()

            for correction in (
                todd.corrections
                .load_corrections()
            ):

                print(
                    correction
                )

            continue

        if command == "questions":

            print()
            print(
                "===== UNRESOLVED QUESTIONS ====="
            )

            print()

            for question in (
                todd.learning.state[
                    "unresolved_questions"
                ].values()
            ):

                if not question[
                    "resolved"
                ]:

                    print(
                        question
                    )

            continue

        trace = todd.cycle(
            user_input
        )

        print_trace(
            trace
        )


if __name__ == "__main__":

    main()

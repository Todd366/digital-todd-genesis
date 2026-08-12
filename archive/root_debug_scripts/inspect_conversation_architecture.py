from pathlib import Path
import ast
import inspect
import importlib


ROOT = Path("core")

TARGETS = {
    "DigitalTodd": "core.todd.todd_core",
    "CognitiveLoop": "core.cognition.cognitive_loop",
    "ToddBrain": "core.intelligence.todd_brain",
    "ConversationManager": "core.conversation.conversation_manager",
    "CommunicationManager": "core.communication.communication_manager",
    "LanguageEngine": "core.communication.language_engine",
    "ExplanationEngine": "core.communication.explanation_engine",
    "ReflectionManager": "core.reflection.reflection_manager",
    "ReflectionEngine": "core.reflection.reflection_engine",
    "SelfModel": "core.self_model.self_model",
    "WorldModel": "core.world_model.world_model",
    "Coordinator": "core.agents.coordinator",
    "ExecutiveEngine": "core.executive.executive_engine",
    "AdaptiveGroundedOrchestrator": "core.cognitive_os.adaptive_orchestrator",
    "GroundedOrchestrator": "core.cognitive_os.grounded_orchestrator",
    "SemanticOrchestrator": "core.cognitive_os.semantic_orchestrator",
    "KnowledgeAssimilator": "core.cognition.knowledge_assimilator",
    "HypothesisEngine": "core.cognition.hypothesis_engine",
    "UncertaintyEngine": "core.cognition.uncertainty_engine",
    "ContradictionEngine": "core.cognition.contradiction_engine",
}


def separator(title):
    print()
    print("=" * 78)
    print(title)
    print("=" * 78)


def inspect_file(module_path):
    file_path = Path(
        module_path.replace(".", "/") + ".py"
    )

    print()
    print(f"[FILE] {file_path}")

    if not file_path.exists():
        print("[MISSING]")
        return

    try:
        source = file_path.read_text(
            encoding="utf-8"
        )

        tree = ast.parse(source)

        classes = []
        functions = []

        for node in tree.body:

            if isinstance(
                node,
                ast.ClassDef
            ):
                classes.append(
                    node.name
                )

                methods = []

                for item in node.body:

                    if isinstance(
                        item,
                        (
                            ast.FunctionDef,
                            ast.AsyncFunctionDef
                        )
                    ):
                        methods.append(
                            item.name
                        )

                print(
                    f"  CLASS: {node.name}"
                )

                if methods:
                    print(
                        "    METHODS: "
                        + ", ".join(methods)
                    )

            elif isinstance(
                node,
                (
                    ast.FunctionDef,
                    ast.AsyncFunctionDef
                )
            ):
                functions.append(
                    node.name
                )

        if functions:
            print(
                "  FUNCTIONS: "
                + ", ".join(functions)
            )

    except Exception as exc:
        print(
            f"[ERROR] {exc}"
        )


def inspect_runtime():

    separator(
        "RUNTIME OBJECT INSPECTION"
    )

    try:

        from core.todd.todd_core import DigitalTodd

        todd = DigitalTodd()

        print(
            "[PASS] DigitalTodd instantiated"
        )

        print()
        print(
            "DIGITAL TODD COMPONENTS:"
        )

        for name in sorted(
            vars(todd).keys()
        ):

            value = getattr(
                todd,
                name
            )

            print(
                f"  - {name}: "
                f"{type(value).__name__}"
            )

        print()
        print(
            "TODD BRAIN MODULES:"
        )

        print(
            f"  Count: "
            f"{len(todd.brain.modules)}"
        )

        if todd.brain.modules:

            for name in todd.brain.modules:
                print(
                    f"  - {name}"
                )

        else:

            print(
                "  [WARNING] No intelligence modules registered"
            )

        print()
        print(
            "COGNITIVE LOOP:"
        )

        print(
            f"  Type: "
            f"{type(todd.cognition).__name__}"
        )

        print(
            "  Process method: "
            f"{hasattr(todd.cognition, 'process')}"
        )

        print()
        print(
            "COMMUNICATION:"
        )

        print(
            f"  Manager attached to Todd: "
            f"{hasattr(todd, 'communication')}"
        )

        communication = getattr(
            todd,
            "communication",
            None
        )

        if communication:

            for name in sorted(
                vars(communication).keys()
            ):

                value = getattr(
                    communication,
                    name
                )

                print(
                    f"  - {name}: "
                    f"{type(value).__name__}"
                )

    except Exception as exc:

        print(
            "[ERROR] Runtime inspection failed:"
        )

        print(
            repr(exc)
        )


def inspect_methods():

    separator(
        "METHOD CAPABILITY INSPECTION"
    )

    for name, module_path in TARGETS.items():

        try:

            module = importlib.import_module(
                module_path
            )

            target = getattr(
                module,
                name
            )

            print()
            print(
                f"[{name}]"
            )

            methods = []

            for attribute_name in dir(
                target
            ):

                if attribute_name.startswith(
                    "_"
                ):
                    continue

                try:

                    attribute = getattr(
                        target,
                        attribute_name
                    )

                    if callable(
                        attribute
                    ):
                        methods.append(
                            attribute_name
                        )

                except Exception:
                    pass

            if methods:

                print(
                    "  Callable methods:"
                )

                for method in methods:

                    print(
                        f"    - {method}"
                    )

            else:

                print(
                    "  [NONE]"
                )

        except Exception as exc:

            print(
                f"[MISSING / ERROR] "
                f"{module_path}: {exc}"
            )


def inspect_architecture():

    separator(
        "DIGITAL TODD CONVERSATIONAL ARCHITECTURE AUDIT"
    )

    print(
        "Purpose:"
    )

    print(
        "Determine which existing components can be connected "
        "to create a genuine conversation pipeline."
    )

    print()
    print(
        "Target pipeline:"
    )

    print(
        "USER INPUT"
    )

    print(
        "  -> Conversation Memory"
    )

    print(
        "  -> Cognitive Processing"
    )

    print(
        "  -> Intelligence / Reasoning"
    )

    print(
        "  -> Reflection / Validation"
    )

    print(
        "  -> Response Generation"
    )

    print(
        "  -> Communication Formatting"
    )

    print(
        "  -> Digital Todd RESPONSE"
    )

    print()
    print(
        "The audit will NOT modify source files."
    )


def main():

    inspect_architecture()

    separator(
        "SOURCE STRUCTURE"
    )

    for name, module_path in TARGETS.items():

        inspect_file(
            module_path
        )

    inspect_methods()

    inspect_runtime()

    separator(
        "FINAL DIAGNOSTIC"
    )

    try:

        from core.todd.todd_core import DigitalTodd

        todd = DigitalTodd()

        checks = {

            "DigitalTodd instantiates":
                True,

            "Cognitive loop available":
                hasattr(
                    todd,
                    "cognition"
                ),

            "Cognitive process available":
                hasattr(
                    todd.cognition,
                    "process"
                ),

            "Memory available":
                hasattr(
                    todd,
                    "memory"
                ),

            "Knowledge available":
                hasattr(
                    todd,
                    "knowledge"
                ),

            "Brain available":
                hasattr(
                    todd,
                    "brain"
                ),

            "Communication available":
                hasattr(
                    todd,
                    "communication"
                ),

            "Conversation layer available":
                hasattr(
                    todd,
                    "conversation"
                ),

            "Brain intelligence modules registered":
                len(
                    todd.brain.modules
                ) > 0,

        }

        for label, result in checks.items():

            print(
                "[PASS]" if result else "[MISSING]",
                label
            )

        print()
        print(
            "RECOMMENDED NEXT STEP:"
        )

        if not checks[
            "Brain intelligence modules registered"
        ]:

            print(
                "  Connect or register intelligence modules "
                "before building the final conversational bridge."
            )

        elif not checks[
            "Communication available"
        ]:

            print(
                "  Connect the communication layer "
                "to the cognitive response pipeline."
            )

        elif not checks[
            "Conversation layer available"
        ]:

            print(
                "  Attach ConversationManager to DigitalTodd."
            )

        else:

            print(
                "  Existing components appear connected. "
                "Inspect the detailed report above before modifying code."
            )

    except Exception as exc:

        print(
            "[FAIL] Final diagnostic error:"
        )

        print(
            repr(exc)
        )

    separator(
        "AUDIT COMPLETE"
    )


if __name__ == "__main__":
    main()

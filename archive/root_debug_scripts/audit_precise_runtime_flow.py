from __future__ import annotations

import ast
import inspect
import importlib
import os
import sys
from pathlib import Path
from collections import defaultdict


ROOT = Path(__file__).resolve().parent


# ============================================================
# CONFIGURATION
# ============================================================

TARGETS = [
    "core.todd.todd_core",
    "core.cognitive_os.adaptive_orchestrator",
    "core.cognitive_os.orchestrator",
    "core.cognitive_os.semantic_orchestrator",
    "core.cognitive_os.grounded_orchestrator",
    "core.cognition.cognitive_loop",

    "core.conversation.conversation_manager",
    "core.conversation.dialogue_memory",
    "core.conversation.response_formatter",
    "core.conversation.response_synthesizer",

    "core.communication.communication_manager",
    "core.communication.language_engine",
    "core.communication.response_intelligence",

    "core.intelligence.cognitive_router",
    "core.intelligence.model_bridge",
    "core.intelligence.todd_brain",
    "core.intelligence.trading_intelligence",

    "core.memory.memory_engine",
    "core.memory.persistent_memory",
    "core.memory.context_manager",

    "core.self_model.self_model",
    "core.self_model.persistent_self_model",
    "core.self_model.identity",
    "core.self_model.capability_state",

    "core.cognitive_state.manager",
    "core.cognitive_state.state",
    "core.cognitive_state.store",

    "core.metacognition.monitor",
    "core.reflection.reflection_manager",

    "core.decision.trading_brain",

    "core.trading.analysis_types",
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

    "runtime.conversation.engine",
    "runtime.digital_todd_runtime",
    "runtime.autonomous_cycle.cycle",
    "runtime.research.research_loop",
    "runtime.self_dialogue.debate",

    "digital_todd.core.digital_todd",
    "digital_todd.core.conversation_engine",
    "digital_todd.memory.memory_manager",
    "digital_todd.storage.storage_manager",
    "digital_todd.trading.bstm_adapter",
]


# ============================================================
# HELPERS
# ============================================================

def header(title: str):
    print()
    print("=" * 90)
    print(title)
    print("=" * 90)


def safe_import(name: str):
    try:
        return importlib.import_module(name)
    except Exception as exc:
        print(f"[IMPORT ERROR] {name}")
        print(f"  {type(exc).__name__}: {exc}")
        return None


def local_module(name: str) -> bool:
    path = ROOT / Path(name.replace(".", "/") + ".py")
    return path.exists()


def source_for_module(name: str):
    path = ROOT / Path(name.replace(".", "/") + ".py")
    if path.exists():
        try:
            return path.read_text(encoding="utf-8")
        except Exception:
            return ""
    return ""


def parse_imports(source: str):
    imports = []

    try:
        tree = ast.parse(source)
    except Exception:
        return imports

    for node in ast.walk(tree):

        if isinstance(node, ast.Import):

            for alias in node.names:
                imports.append(alias.name)

        elif isinstance(node, ast.ImportFrom):

            if node.module:
                imports.append(node.module)

    return sorted(set(imports))


def resolve_local_import(name: str):
    parts = name.split(".")

    for i in range(len(parts), 0, -1):

        candidate = ".".join(parts[:i])

        if local_module(candidate):
            return candidate

    return None


def inspect_classes(module):
    results = []

    if module is None:
        return results

    for name, obj in inspect.getmembers(module, inspect.isclass):

        if getattr(obj, "__module__", None) != module.__name__:
            continue

        methods = []

        for method_name, method in inspect.getmembers(
            obj,
            inspect.isfunction,
        ):

            if getattr(method, "__module__", None) != module.__name__:
                continue

            methods.append(method_name)

        results.append(
            {
                "class": name,
                "methods": sorted(methods),
            }
        )

    return results


def inspect_functions(module):
    results = []

    if module is None:
        return results

    for name, obj in inspect.getmembers(
        module,
        inspect.isfunction,
    ):

        if getattr(obj, "__module__", None) != module.__name__:
            continue

        results.append(name)

    return sorted(results)


# ============================================================
# MODULE INVENTORY
# ============================================================

header("1. MODULE LOADABILITY")

loaded = {}
failed = {}

for target in TARGETS:

    if not local_module(target):
        continue

    module = safe_import(target)

    if module is None:
        failed[target] = True
    else:
        loaded[target] = module

print()
print(f"LOCAL TARGET MODULES : {len(TARGETS)}")
print(f"SUCCESSFULLY LOADED  : {len(loaded)}")
print(f"FAILED TO LOAD       : {len(failed)}")

if failed:

    print()
    print("FAILED MODULES:")

    for name in failed:
        print(f"  - {name}")


# ============================================================
# CLASS / FUNCTION INVENTORY
# ============================================================

header("2. LIVE CLASS AND FUNCTION INVENTORY")

for name, module in loaded.items():

    classes = inspect_classes(module)
    functions = inspect_functions(module)

    if not classes and not functions:
        continue

    print()
    print(f"[MODULE] {name}")

    for item in classes:

        print(
            f"  CLASS: {item['class']}"
        )

        if item["methods"]:

            print(
                "    METHODS: "
                + ", ".join(
                    item["methods"]
                )
            )

    if functions:

        print(
            "  FUNCTIONS: "
            + ", ".join(functions)
        )


# ============================================================
# STATIC INTERNAL DEPENDENCY MAP
# ============================================================

header("3. INTERNAL DEPENDENCY MAP")

dependency_graph = defaultdict(set)

for name in loaded:

    source = source_for_module(name)

    for imported in parse_imports(source):

        resolved = resolve_local_import(
            imported
        )

        if resolved:
            dependency_graph[name].add(
                resolved
            )

for source, targets in sorted(
    dependency_graph.items()
):

    print()
    print(source)

    for target in sorted(targets):

        print(
            f"    -> {target}"
        )


# ============================================================
# REVERSE DEPENDENCY MAP
# ============================================================

header("4. REVERSE DEPENDENCY MAP")

reverse_graph = defaultdict(set)

for source, targets in dependency_graph.items():

    for target in targets:

        reverse_graph[target].add(
            source
        )

for target in sorted(reverse_graph):

    print()
    print(target)

    for source in sorted(
        reverse_graph[target]
    ):

        print(
            f"    <- {source}"
        )


# ============================================================
# ARCHITECTURAL ENTRY POINTS
# ============================================================

header("5. POSSIBLE DIGITAL TODD ENTRY POINTS")

entry_candidates = [

    "activate_digital_todd",

    "run_digital_todd",

    "interfaces.cli.digital_todd",

    "runtime.conversation.engine",

    "digital_todd.core.digital_todd",

    "core.todd.todd_core",

]

for name in entry_candidates:

    path = ROOT / Path(
        name.replace(".", "/")
        + ".py"
    )

    if path.exists():

        print()
        print(
            f"[ENTRY CANDIDATE] {name}"
        )

        source = path.read_text(
            encoding="utf-8"
        )

        tree = ast.parse(source)

        for node in ast.walk(tree):

            if isinstance(
                node,
                ast.Call,
            ):

                if isinstance(
                    node.func,
                    ast.Name,
                ):

                    print(
                        "  CALL:",
                        node.func.id,
                    )

                elif isinstance(
                    node.func,
                    ast.Attribute,
                ):

                    print(
                        "  CALL:",
                        node.func.attr,
                    )


# ============================================================
# CLASS OWNERSHIP
# ============================================================

header("6. DIGITAL TODD CLASS OWNERSHIP")

for name, module in loaded.items():

    for item in inspect_classes(module):

        class_name = item["class"]

        if (
            "Todd"
            in class_name
            or "Conversation"
            in class_name
            or "Brain"
            in class_name
            or "Orchestrator"
            in class_name
            or "SelfModel"
            in class_name
        ):

            print(
                f"{name}.{class_name}"
            )


# ============================================================
# MEMORY SYSTEMS
# ============================================================

header("7. MEMORY ARCHITECTURE")

memory_keywords = [
    "memory",
    "dialogue",
    "ledger",
    "context",
    "knowledge",
]

for name, module in loaded.items():

    if any(
        keyword in name.lower()
        for keyword in memory_keywords
    ):

        print(
            f"  {name}"
        )


# ============================================================
# SELF / IDENTITY SYSTEMS
# ============================================================

header("8. SELF / IDENTITY ARCHITECTURE")

for name, module in loaded.items():

    if any(
        keyword in name.lower()
        for keyword in [
            "self_model",
            "identity",
            "cognitive_state",
            "genesis_state",
        ]
    ):

        print(
            f"  {name}"
        )


# ============================================================
# TRADING ARCHITECTURE
# ============================================================

header("9. TRADING ARCHITECTURE")

for name, module in loaded.items():

    if any(
        keyword in name.lower()
        for keyword in [
            "trading",
            "bstm",
            "market",
            "decision",
        ]
    ):

        print(
            f"  {name}"
        )


# ============================================================
# DUPLICATE CONCEPT DETECTION
# ============================================================

header("10. DUPLICATE / OVERLAPPING CONCEPTS")

concepts = {

    "Digital Todd":
        [
            "core.todd.todd_core",
            "digital_todd.core.digital_todd",
        ],

    "Conversation":
        [
            "runtime.conversation.engine",
            "core.conversation.conversation_manager",
            "core.trading.trading_conversation",
            "core.trading.trading_conversation_engine",
            "digital_todd.core.conversation_engine",
        ],

    "Orchestration":
        [
            "core.cognitive_os.adaptive_orchestrator",
            "core.cognitive_os.orchestrator",
            "core.cognitive_os.semantic_orchestrator",
            "core.cognitive_os.grounded_orchestrator",
        ],

    "Trading Intelligence":
        [
            "core.decision.trading_brain",
            "core.intelligence.trading_intelligence",
            "core.trading.digital_todd_trading_intelligence",
            "engines.bstm_x.core.decision_engine",
            "engines.bstm_x.core.digital_todd_trading",
        ],

    "Memory":
        [
            "core.memory.memory_engine",
            "core.memory.persistent_memory",
            "core.memory.context_manager",
            "core.conversation.dialogue_memory",
            "digital_todd.memory.memory_manager",
            "core.cognitive_ledger.ledger",
        ],

    "Self Model":
        [
            "core.self_model.self_model",
            "core.self_model.model",
            "core.self_model.persistent_self_model",
            "core.self_model.identity",
            "core.identity.identity",
            "core.identity.genesis_identity",
        ],

}

for concept, modules in concepts.items():

    print()
    print(
        f"[{concept}]"
    )

    for module in modules:

        if local_module(module):

            print(
                f"  - {module}"
            )


# ============================================================
# SUMMARY
# ============================================================

header("11. PRECISE ARCHITECTURE AUDIT SUMMARY")

print()
print(
    "This audit is intentionally descriptive."
)

print(
    "No files were modified."
)

print()
print(
    "The next stage is to trace actual runtime calls."
)

print(
    "Static imports show connectivity."
)

print(
    "Runtime tracing will show real execution."
)

print()
print(
    "IMPORTANT:"
)

print(
    "A module being imported does NOT prove that its "
    "logic participates in the live Digital Todd pipeline."
)

print(
    "The next audit must therefore instrument the "
    "actual conversation and trading execution paths."
)

print()
print(
    "AUDIT COMPLETE"
)


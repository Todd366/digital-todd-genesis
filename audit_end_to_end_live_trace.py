#!/usr/bin/env python3

"""
DIGITAL TODD — END-TO-END LIVE COGNITIVE TRACE

Purpose:
Trace one user message through the Digital Todd runtime and determine
exactly which components participate in the live cognitive loop.

13 TRACE POINTS:

1. Message entry
2. Intent detection
3. Concept extraction
4. Memory retrieval
5. Knowledge library retrieval
6. Skill / intelligence routing
7. Model Bridge invocation
8. Model input / prompt
9. Model output
10. Reasoning / orchestration
11. Response synthesis
12. Memory / learning write-back
13. Final user response

This script is diagnostic only.
It should not intentionally modify the Digital Todd architecture.
"""

import inspect
import traceback
from datetime import datetime


TEST_MESSAGE = "Can I trade gold now?"


def section(title):
    print("\n" + "=" * 78)
    print(title)
    print("=" * 78)


def subsection(title):
    print("\n" + "-" * 78)
    print(title)
    print("-" * 78)


def safe_call(label, func, *args, **kwargs):
    """
    Execute a function while recording whether it succeeded.
    """
    print(f"\n[TRACE] {label}")

    try:
        result = func(*args, **kwargs)

        print("[PASS] Call completed")
        print(f"[TYPE] {type(result).__name__}")

        if result is not None:
            text = repr(result)

            if len(text) > 3000:
                text = text[:3000] + "\n...[OUTPUT TRUNCATED]..."

            print("[OUTPUT]")
            print(text)

        return result

    except Exception as exc:
        print("[ERROR] Call failed")
        print(f"[TYPE] {type(exc).__name__}")
        print(f"[MESSAGE] {exc}")

        traceback.print_exc(limit=3)

        return None


def inspect_method(obj, method_name):
    """
    Print basic information about a method without executing it.
    """
    try:
        method = getattr(obj, method_name)

        print(f"\n[FOUND] {obj.__class__.__name__}.{method_name}")
        print(f"[SIGNATURE] {inspect.signature(method)}")

        try:
            source = inspect.getsource(method)
            print("[SOURCE PREVIEW]")
            print(source[:2500])
        except Exception:
            print("[SOURCE] Unable to retrieve")

        return method

    except Exception as exc:
        print(f"[NOT FOUND] {method_name}: {exc}")
        return None


def main():

    section("DIGITAL TODD END-TO-END LIVE COGNITIVE TRACE")

    print(f"Trace time : {datetime.now().isoformat()}")
    print(f"Test input : {TEST_MESSAGE}")

    # ------------------------------------------------------------------
    # IMPORTS
    # ------------------------------------------------------------------

    section("LOADING RUNTIME COMPONENTS")

    components = {}

    imports = {
        "ConversationEngine":
            ("runtime.conversation.engine", "ConversationEngine"),

        "AdaptiveGroundedOrchestrator":
            ("core.cognitive_os.adaptive_orchestrator",
             "AdaptiveGroundedOrchestrator"),

        "SemanticCognitiveOrchestrator":
            ("core.cognitive_os.semantic_orchestrator",
             "SemanticCognitiveOrchestrator"),

        "ResponseIntelligence":
            ("core.communication.response_intelligence",
             "ResponseIntelligence"),

        "ResponseSynthesizer":
            ("core.conversation.response_synthesizer",
             "ResponseSynthesizer"),

        "LanguageEngine":
            ("core.communication.language_engine",
             "LanguageEngine"),

        "PersistentMemory":
            ("core.memory.persistent_memory",
             "PersistentMemory"),

        "ModelBridge":
            ("core.intelligence.model_bridge",
             "ModelBridge"),

        "CognitiveRouter":
            ("core.intelligence.cognitive_router",
             "CognitiveRouter"),

        "TradingIntelligence":
            ("core.intelligence.trading_intelligence",
             "TradingIntelligence"),
    }

    for name, (module_name, class_name) in imports.items():

        try:
            module = __import__(
                module_name,
                fromlist=[class_name]
            )

            cls = getattr(module, class_name)

            components[name] = {
                "module": module,
                "class": cls,
            }

            print(f"[PASS] {name}")
            print(f"       Module : {module_name}")
            print(f"       Class  : {class_name}")

        except Exception as exc:

            print(f"[FAIL] {name}")
            print(f"       {exc}")

    # ------------------------------------------------------------------
    # CONVERSATION ENGINE
    # ------------------------------------------------------------------

    section("INITIALISING CONVERSATION ENGINE")

    EngineClass = components["ConversationEngine"]["class"]

    try:
        engine = EngineClass()

        print("[PASS] ConversationEngine instantiated")
        print(f"[OBJECT] {engine}")

    except Exception as exc:

        print("[FAIL] ConversationEngine could not initialise")
        print(exc)
        traceback.print_exc(limit=5)
        return

    # ------------------------------------------------------------------
    # INSPECT LIVE ENGINE
    # ------------------------------------------------------------------

    section("LIVE ENGINE METHODS")

    for method_name in [
        "answer",
        "cognitive_response",
        "remember_conversation",
        "search_memory",
        "search_states",
    ]:
        inspect_method(engine, method_name)

    # ------------------------------------------------------------------
    # 1. MESSAGE ENTRY
    # ------------------------------------------------------------------

    section("1. MESSAGE ENTRY")

    print("[INPUT]")
    print(TEST_MESSAGE)

    print("\n[ENGINE STATE]")
    print(vars(engine))

    # ------------------------------------------------------------------
    # 2. INTENT DETECTION
    # ------------------------------------------------------------------

    section("2. INTENT DETECTION")

    orchestrator = getattr(
        engine,
        "orchestrator",
        None
    )

    if orchestrator:

        print(
            f"[FOUND] Orchestrator: "
            f"{orchestrator.__class__.__name__}"
        )

        intent = safe_call(
            "Detect intent",
            orchestrator.detect_intent,
            TEST_MESSAGE
        )

    else:

        print("[NOT FOUND] engine.orchestrator")
        intent = None

    # ------------------------------------------------------------------
    # 3. CONCEPT EXTRACTION
    # ------------------------------------------------------------------

    section("3. CONCEPT EXTRACTION")

    concepts = None

    if orchestrator and hasattr(
        orchestrator,
        "extract_concepts"
    ):

        concepts = safe_call(
            "Extract concepts",
            orchestrator.extract_concepts,
            TEST_MESSAGE
        )

    else:

        print("[NOT AVAILABLE] extract_concepts")

    # ------------------------------------------------------------------
    # 4. MEMORY RETRIEVAL
    # ------------------------------------------------------------------

    section("4. MEMORY RETRIEVAL")

    memory_results = None

    if hasattr(engine, "search_memory"):

        memory_results = safe_call(
            "Search conversation memory",
            engine.search_memory,
            TEST_MESSAGE
        )

    else:

        print("[NOT AVAILABLE] engine.search_memory")

    # ------------------------------------------------------------------
    # 5. KNOWLEDGE LIBRARY
    # ------------------------------------------------------------------

    section("5. KNOWLEDGE LIBRARY RETRIEVAL")

    library = getattr(
        engine,
        "library",
        None
    )

    if library:

        print(
            f"[FOUND] Library: "
            f"{library.__class__.__name__}"
        )

        for method_name in [
            "search",
            "retrieve",
            "query",
            "find",
        ]:

            if hasattr(library, method_name):

                safe_call(
                    f"Knowledge library: {method_name}",
                    getattr(library, method_name),
                    TEST_MESSAGE
                )

                break

        else:

            print(
                "[WARN] Library exists but no obvious "
                "search/retrieve/query method found"
            )

    else:

        print(
            "[WARN] engine.library not directly exposed"
        )

    # ------------------------------------------------------------------
    # 6. SKILL / INTELLIGENCE ROUTING
    # ------------------------------------------------------------------

    section("6. SKILL / INTELLIGENCE ROUTING")

    router = getattr(
        engine,
        "router",
        None
    )

    if router:

        print(
            f"[FOUND] Router: "
            f"{router.__class__.__name__}"
        )

        for method_name in [
            "route",
            "classify",
            "select",
            "dispatch",
            "decide",
        ]:

            if hasattr(router, method_name):

                safe_call(
                    f"Router: {method_name}",
                    getattr(router, method_name),
                    TEST_MESSAGE
                )

                break

        else:

            print(
                "[WARN] Router exists but no obvious "
                "routing method found"
            )

    else:

        print("[WARN] engine.router not found")

    trading = getattr(
        engine,
        "trading_intelligence",
        None
    )

    if trading:

        print(
            f"\n[FOUND] Trading Intelligence: "
            f"{trading.__class__.__name__}"
        )

        for method_name in [
            "analyze",
            "process",
            "evaluate",
            "respond",
            "query",
        ]:

            if hasattr(trading, method_name):

                safe_call(
                    f"Trading Intelligence: {method_name}",
                    getattr(trading, method_name),
                    TEST_MESSAGE
                )

                break

        else:

            print(
                "[WARN] Trading Intelligence exists "
                "but no obvious query method found"
            )

    else:

        print("[WARN] Trading Intelligence not exposed")

    # ------------------------------------------------------------------
    # 7. MODEL BRIDGE
    # ------------------------------------------------------------------

    section("7. MODEL BRIDGE INVOCATION")

    model_bridge = getattr(
        engine,
        "model_bridge",
        None
    )

    if model_bridge:

        print(
            f"[FOUND] Model Bridge: "
            f"{model_bridge.__class__.__name__}"
        )

        print("[MODEL BRIDGE STATE]")
        print(vars(model_bridge))

        bridge_methods = [
            "generate",
            "complete",
            "chat",
            "respond",
            "infer",
            "call",
            "invoke",
        ]

        found_bridge_method = None

        for method_name in bridge_methods:

            if hasattr(
                model_bridge,
                method_name
            ):

                found_bridge_method = method_name

                print(
                    f"[FOUND] Candidate model method: "
                    f"{method_name}"
                )

                inspect_method(
                    model_bridge,
                    method_name
                )

                break

        if not found_bridge_method:

            print(
                "[WARN] No standard model invocation "
                "method detected"
            )

    else:

        print(
            "[NOT CONNECTED] "
            "engine.model_bridge not exposed"
        )

    # ------------------------------------------------------------------
    # 8. MODEL INPUT / PROMPT
    # ------------------------------------------------------------------

    section("8. MODEL INPUT / PROMPT TRACE")

    print(
        "[INFO] This requires tracing the actual invocation "
        "inside the live runtime."
    )

    print(
        "[INFO] Inspecting engine cognitive response method."
    )

    if hasattr(
        engine,
        "cognitive_response"
    ):

        inspect_method(
            engine,
            "cognitive_response"
        )

    # ------------------------------------------------------------------
    # 9. MODEL OUTPUT
    # ------------------------------------------------------------------

    section("9. MODEL OUTPUT")

    print(
        "[INFO] Model output can only be confirmed if "
        "the ModelBridge is actually invoked by the runtime."
    )

    # ------------------------------------------------------------------
    # 10. REASONING / ORCHESTRATION
    # ------------------------------------------------------------------

    section("10. REASONING / ORCHESTRATION")

    if orchestrator:

        print(
            f"[ORCHESTRATOR] "
            f"{orchestrator.__class__.__name__}"
        )

        for method_name in [
            "perceive",
            "reason",
            "reflect",
            "respond",
            "cycle",
        ]:

            if hasattr(
                orchestrator,
                method_name
            ):

                inspect_method(
                    orchestrator,
                    method_name
                )

    # ------------------------------------------------------------------
    # 11. RESPONSE SYNTHESIS
    # ------------------------------------------------------------------

    section("11. RESPONSE SYNTHESIS")

    synthesizer = getattr(
        engine,
        "response_synthesizer",
        None
    )

    if synthesizer:

        print(
            f"[FOUND] Response Synthesizer: "
            f"{synthesizer.__class__.__name__}"
        )

        inspect_method(
            synthesizer,
            "synthesize"
        )

    else:

        print(
            "[WARN] Response Synthesizer "
            "not exposed"
        )

    # ------------------------------------------------------------------
    # 12. MEMORY / LEARNING WRITE-BACK
    # ------------------------------------------------------------------

    section("12. MEMORY / LEARNING WRITE-BACK")

    print(
        "[INFO] Inspecting conversation memory method."
    )

    if hasattr(
        engine,
        "remember_conversation"
    ):

        inspect_method(
            engine,
            "remember_conversation"
        )

    print(
        "\n[INFO] Inspecting orchestrator learning methods."
    )

    if orchestrator:

        for method_name in [
            "learn",
            "learn_adaptively",
            "reflect",
        ]:

            if hasattr(
                orchestrator,
                method_name
            ):

                inspect_method(
                    orchestrator,
                    method_name
                )

    # ------------------------------------------------------------------
    # 13. FINAL USER RESPONSE
    # ------------------------------------------------------------------

    section("13. FINAL USER RESPONSE")

    print(
        "[INFO] Performing final live engine call."
    )

    print(
        "[WARNING] This may create a conversation "
        "memory entry depending on engine implementation."
    )

    if hasattr(
        engine,
        "answer"
    ):

        final_response = safe_call(
            "ConversationEngine.answer",
            engine.answer,
            TEST_MESSAGE
        )

        print("\n[FINAL RESPONSE]")
        print(final_response)

    else:

        print(
            "[FAIL] ConversationEngine.answer "
            "not available"
        )

    # ------------------------------------------------------------------
    # FINAL DIAGNOSTIC
    # ------------------------------------------------------------------

    section("FINAL DIAGNOSTIC SUMMARY")

    print("""
The audit has now examined:

[1]  Message entry
[2]  Intent detection
[3]  Concept extraction
[4]  Memory retrieval
[5]  Knowledge retrieval
[6]  Skill / intelligence routing
[7]  Model Bridge
[8]  Model input
[9]  Model output
[10] Reasoning / orchestration
[11] Response synthesis
[12] Memory / learning write-back
[13] Final response

IMPORTANT:
This is an observational audit.
A PASS means a component or method was found and/or executed.
It does NOT automatically prove that every component is connected
to the same live execution path.

The next step after this audit is to inspect the exact runtime call
chain and determine which of the 13 stages are truly connected.
""")


if __name__ == "__main__":
    main()

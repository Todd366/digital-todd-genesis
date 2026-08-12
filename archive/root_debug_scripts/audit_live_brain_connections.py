import ast
from pathlib import Path


ENGINE = Path("runtime/conversation/engine.py")


print("=" * 70)
print("DIGITAL TODD LIVE BRAIN CONNECTION AUDIT")
print("=" * 70)


source = ENGINE.read_text()

try:
    tree = ast.parse(source)
except SyntaxError as e:
    print("[FAIL] engine.py syntax error")
    print(e)
    raise SystemExit(1)


print("\n[PASS] engine.py parses successfully")


# ------------------------------------------------------------
# CLASS / METHOD INVENTORY
# ------------------------------------------------------------

print("\n" + "-" * 70)
print("CLASSES AND METHODS")
print("-" * 70)


for node in tree.body:

    if isinstance(node, ast.ClassDef):

        print(f"\nCLASS: {node.name}")

        for item in node.body:

            if isinstance(
                item,
                (ast.FunctionDef, ast.AsyncFunctionDef)
            ):

                print(
                    f"  [METHOD] {item.name} "
                    f"(line {item.lineno})"
                )


# ------------------------------------------------------------
# REFERENCE AUDIT
# ------------------------------------------------------------

targets = {

    "Cognitive Router":
        [
            "CognitiveRouter",
            "self.router",
            ".router."
        ],

    "Trading Intelligence":
        [
            "TradingIntelligence",
            "self.trading_intelligence",
            "trading_intelligence."
        ],

    "Model Bridge":
        [
            "ModelBridge",
            "self.model_bridge",
            "model_bridge."
        ],

    "Response Synthesizer":
        [
            "ResponseSynthesizer",
            "self.response_synthesizer",
            "response_synthesizer."
        ],

    "Response Intelligence":
        [
            "ResponseIntelligence",
            "self.response_intelligence",
            "response_intelligence."
        ],

    "Language Engine":
        [
            "LanguageEngine",
            "self.language_engine",
            "language_engine."
        ],

    "Orchestrator":
        [
            "AdaptiveGroundedOrchestrator",
            "self.orchestrator",
            "orchestrator."
        ],

    "Memory":
        [
            "CognitiveLedger",
            "self.ledger",
            "search_memory",
            "remember_conversation"
        ],

    "Cognitive State":
        [
            "CognitiveStateStore",
            "self.states",
            "search_states"
        ]
}


print("\n" + "-" * 70)
print("LIVE CONNECTION REFERENCES")
print("-" * 70)


lines = source.splitlines()


for category, patterns in targets.items():

    print(f"\n[{category}]")

    found = False

    for number, line in enumerate(
        lines,
        start=1
    ):

        for pattern in patterns:

            if pattern in line:

                print(
                    f"  [FOUND] line {number}: "
                    f"{line.strip()}"
                )

                found = True
                break

    if not found:

        print("  [NOT FOUND]")


# ------------------------------------------------------------
# AST CALL AUDIT
# ------------------------------------------------------------

print("\n" + "-" * 70)
print("METHOD CALL AUDIT")
print("-" * 70)


calls = []

for node in ast.walk(tree):

    if isinstance(node, ast.Call):

        if isinstance(
            node.func,
            ast.Attribute
        ):

            calls.append(
                ast.unparse(node.func)
            )

        elif isinstance(
            node.func,
            ast.Name
        ):

            calls.append(
                node.func.id
            )


interesting = [

    call
    for call in calls
    if any(
        keyword in call.lower()
        for keyword in [
            "router",
            "trading",
            "model",
            "synth",
            "response",
            "language",
            "orchestrator",
            "memory",
            "state"
        ]
    )
]


for call in sorted(
    set(interesting)
):

    print(
        f"[CALL] {call}"
    )


# ------------------------------------------------------------
# FINAL DIAGNOSTIC
# ------------------------------------------------------------

print("\n" + "=" * 70)
print("CONNECTION DIAGNOSTIC")
print("=" * 70)


checks = {

    "Router instantiated":
        "self.router" in source,

    "Router actively called":
        ".router." in source,

    "Trading Intelligence instantiated":
        "self.trading_intelligence" in source,

    "Trading Intelligence actively called":
        "trading_intelligence." in source,

    "Model Bridge instantiated":
        "self.model_bridge" in source,

    "Model Bridge actively called":
        "model_bridge." in source,

    "Response Synthesizer connected":
        "self.response_synthesizer" in source,

    "Response Intelligence connected":
        "self.response_intelligence" in source,

    "Language Engine connected":
        "self.language_engine" in source,

    "Orchestrator connected":
        "self.orchestrator" in source,

    "Memory connected":
        "self.ledger" in source,

    "Cognitive State connected":
        "self.states" in source,
}


for name, status in checks.items():

    print(
        "[PASS]" if status else "[WARN]",
        name
    )


print("\n" + "=" * 70)
print("AUDIT COMPLETE")
print("=" * 70)

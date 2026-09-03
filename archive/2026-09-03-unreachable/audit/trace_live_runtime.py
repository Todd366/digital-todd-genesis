from pathlib import Path
import ast
import json
import re
from collections import defaultdict

ROOT = Path(".").resolve()

TARGETS = [
    "digital_todd/core/digital_todd.py",
    "digital_todd/core/conversation_engine.py",
    "runtime/conversation/engine.py",
    "runtime/digital_todd_runtime.py",
    "core/cognitive_os/kernel.py",
    "core/cognitive_os/orchestrator.py",
    "core/cognitive_os/event_bus.py",
    "core/system/module_registry.py",
    "core/router/capability_router.py",
    "digital_todd/trading/bstm_adapter.py",
    "engines/bstm_x/core/digital_todd_trading.py",
]

ENTRYPOINT_PATTERNS = [
    "if __name__",
    "def main",
    "class ",
    "def run",
    "def start",
    "def execute",
    "def ask",
    "def respond",
    "def process",
    "def handle",
    "def route",
    "def dispatch",
    "def cycle",
    "def tick",
    "def heartbeat",
    "def research",
    "def learn",
    "def reflect",
]

IMPORT_TARGETS = [
    "digital_todd",
    "runtime",
    "core",
    "engines",
    "DigitalTodd",
    "ConversationEngine",
    "Cognitive",
    "Orchestrator",
    "Kernel",
    "EventBus",
    "ModuleRegistry",
    "CapabilityRouter",
    "BSTM",
    "Trading",
    "Memory",
    "Research",
    "Learning",
    "Reflection",
]


def read_file(path):
    try:
        return path.read_text(encoding="utf-8")
    except Exception as exc:
        return f"<<READ ERROR: {exc}>>"


def parse_file(path):
    try:
        return ast.parse(read_file(path))
    except Exception as exc:
        return None, str(exc)
    except BaseException as exc:
        return None, str(exc)


def relative(path):
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


report = {
    "repository": str(ROOT),
    "targets": {},
    "reverse_references": {},
    "runtime_entrypoints": [],
    "possible_runtime_bridges": [],
    "warnings": [],
}


# ------------------------------------------------------------
# 1. Inspect designated runtime targets
# ------------------------------------------------------------

for target in TARGETS:
    path = ROOT / target

    item = {
        "exists": path.exists(),
        "path": target,
        "imports": [],
        "definitions": [],
        "calls": [],
        "entrypoint_signals": [],
        "references_to_other_targets": [],
        "errors": [],
    }

    if not path.exists():
        item["errors"].append("FILE DOES NOT EXIST")
        report["targets"][target] = item
        continue

    source = read_file(path)

    try:
        tree = ast.parse(source)
    except Exception as exc:
        item["errors"].append(f"AST PARSE ERROR: {exc}")
        report["targets"][target] = item
        continue

    for node in ast.walk(tree):

        if isinstance(node, ast.Import):
            for alias in node.names:
                item["imports"].append(alias.name)

        elif isinstance(node, ast.ImportFrom):
            item["imports"].append({
                "module": node.module,
                "symbols": [a.name for a in node.names],
            })

        elif isinstance(
            node,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
                ast.ClassDef,
            ),
        ):
            item["definitions"].append({
                "type": type(node).__name__,
                "name": node.name,
                "line": node.lineno,
            })

            if node.name in {
                "main",
                "run",
                "start",
                "execute",
                "ask",
                "respond",
                "process",
                "handle",
                "route",
                "dispatch",
                "cycle",
                "tick",
                "heartbeat",
                "research",
                "learn",
                "reflect",
            }:
                item["entrypoint_signals"].append({
                    "name": node.name,
                    "line": node.lineno,
                })

        elif isinstance(node, ast.Call):

            if isinstance(node.func, ast.Name):
                item["calls"].append({
                    "name": node.func.id,
                    "line": node.lineno,
                })

            elif isinstance(node.func, ast.Attribute):
                item["calls"].append({
                    "name": node.func.attr,
                    "line": node.lineno,
                })

    for other in TARGETS:
        if other == target:
            continue

        module_guess = other[:-3].replace("/", ".").replace("__init__", "")

        if module_guess and module_guess in source:
            item["references_to_other_targets"].append(other)

    report["targets"][target] = item


# ------------------------------------------------------------
# 2. Build reverse-reference map across repository Python files
# ------------------------------------------------------------

python_files = []

for base in [
    ROOT / "digital_todd",
    ROOT / "runtime",
    ROOT / "core",
    ROOT / "engines",
    ROOT / "interfaces",
]:
    if base.exists():
        python_files.extend(
            p for p in base.rglob("*.py")
            if "__pycache__" not in p.parts
            and ".bak" not in p.name
        )

python_files = sorted(set(python_files))

for target in TARGETS:
    target_path = ROOT / target
    module_name = target[:-3].replace("/", ".")

    if module_name.endswith(".__init__"):
        module_name = module_name[:-9]

    refs = []

    for path in python_files:
        if path == target_path:
            continue

        try:
            source = path.read_text(encoding="utf-8")
        except Exception:
            continue

        if module_name in source or target.replace("/", "/") in source:
            refs.append(relative(path))

    report["reverse_references"][target] = refs


# ------------------------------------------------------------
# 3. Search for runtime bridge signals
# ------------------------------------------------------------

bridge_patterns = [
    r"DigitalTodd\s*\(",
    r"ConversationEngine\s*\(",
    r"Cognitive.*Engine\s*\(",
    r"Orchestrator\s*\(",
    r"Kernel\s*\(",
    r"EventBus\s*\(",
    r"ModuleRegistry\s*\(",
    r"CapabilityRouter\s*\(",
    r"BSTM.*Engine\s*\(",
    r"DigitalToddTradingEngine\s*\(",
    r"autonomous",
    r"background",
    r"heartbeat",
    r"event_bus",
    r"capability_router",
    r"module_registry",
    r"conversation",
    r"cognitive",
    r"research_loop",
    r"reflection",
    r"learning",
]

for path in python_files:

    try:
        source = path.read_text(encoding="utf-8")
    except Exception:
        continue

    matches = []

    for pattern in bridge_patterns:
        for match in re.finditer(pattern, source, re.IGNORECASE):
            line_no = source[:match.start()].count("\n") + 1

            start = max(0, line_no - 2)
            lines = source.splitlines()

            snippet = "\n".join(
                lines[start:min(len(lines), line_no + 1)]
            )

            matches.append({
                "pattern": pattern,
                "line": line_no,
                "snippet": snippet,
            })

    if matches:
        report["possible_runtime_bridges"].append({
            "file": relative(path),
            "matches": matches[:100],
        })


# ------------------------------------------------------------
# 4. Detect likely executable entry points
# ------------------------------------------------------------

for path in python_files:

    try:
        source = path.read_text(encoding="utf-8")
    except Exception:
        continue

    if "__main__" in source:
        report["runtime_entrypoints"].append({
            "file": relative(path),
            "reason": "__main__ block detected",
        })

    if re.search(r"\bdef\s+main\s*\(", source):
        report["runtime_entrypoints"].append({
            "file": relative(path),
            "reason": "main() detected",
        })


# ------------------------------------------------------------
# 5. Identify likely duplicate orchestration systems
# ------------------------------------------------------------

orchestration_candidates = []

for path in python_files:

    name = path.name.lower()

    if any(
        token in name
        for token in [
            "runtime",
            "orchestrator",
            "kernel",
            "conversation",
            "engine",
            "manager",
            "router",
            "cycle",
            "event_bus",
        ]
    ):
        orchestration_candidates.append(relative(path))

report["orchestration_candidates"] = sorted(
    set(orchestration_candidates)
)


# ------------------------------------------------------------
# 6. Write report
# ------------------------------------------------------------

out = ROOT / "audit" / "live_runtime_trace.json"

out.write_text(
    json.dumps(
        report,
        indent=2,
        default=str,
    ),
    encoding="utf-8",
)

# ------------------------------------------------------------
# 7. Human-readable summary
# ------------------------------------------------------------

print("=" * 90)
print("DIGITAL TODD — LIVE RUNTIME TRACE")
print("=" * 90)

print()
print("REPOSITORY")
print(ROOT)

print()
print("=" * 90)
print("TARGET FILE STATUS")
print("=" * 90)

for target, item in report["targets"].items():
    status = "PRESENT" if item["exists"] else "MISSING"
    print(f"[{status}] {target}")

    if item["errors"]:
        for error in item["errors"]:
            print(f"    ERROR: {error}")

print()
print("=" * 90)
print("REVERSE REFERENCES")
print("=" * 90)

for target, refs in report["reverse_references"].items():
    print()
    print(target)

    if refs:
        for ref in refs:
            print(f"    <- {ref}")
    else:
        print("    <- NO REVERSE REFERENCES FOUND")

print()
print("=" * 90)
print("RUNTIME ENTRYPOINTS")
print("=" * 90)

for item in report["runtime_entrypoints"]:
    print(
        f"{item['file']} :: {item['reason']}"
    )

print()
print("=" * 90)
print("ORCHESTRATION CANDIDATES")
print("=" * 90)

for item in report["orchestration_candidates"]:
    print(item)

print()
print("=" * 90)
print("POSSIBLE RUNTIME BRIDGES")
print("=" * 90)

for item in report["possible_runtime_bridges"]:
    print()
    print(item["file"])

    for match in item["matches"][:20]:
        print(
            f"    line {match['line']} "
            f"[{match['pattern']}]"
        )

print()
print("=" * 90)
print("REPORT WRITTEN")
print("=" * 90)
print(ROOT / "audit" / "live_runtime_trace.json")

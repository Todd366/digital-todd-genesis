#!/usr/bin/env python3

"""
DIGITAL TODD — PHASE 2 RUNTIME TRUTH & FUNCTIONAL CONNECTIVITY AUDIT

Purpose:
Perform a deeper read-only audit of the actual runtime architecture.

Phase 1 answered:
What exists?
What appears connected by static imports?
What appears unreachable?

Phase 2 answers:
What does the production runtime ACTUALLY instantiate?
What classes are actually constructed?
What methods are actually called?
Which cognitive modules participate in the live path?
Which response layers participate in the live path?
Which trading modules participate in the live path?
Where do architectural components become disconnected?
Which modules are statically connected but functionally unused?
Which modules are functionally active but absent from the intended architecture?

This audit does NOT modify production source code.

Outputs:
data/audit/phase_2_runtime_truth/
runtime_truth_report.json
runtime_truth_report.txt
runtime_import_trace.json
constructor_trace.json
call_surface.json
production_path.json
component_status.json
trading_path.json
response_path.json
cognitive_path.json
persistence_path.json
phase_2_manifest.json

The audit uses static source inspection plus controlled subprocess
execution where possible.

No production code is intentionally modified.
"""

from __future__ import annotations

import ast
import json
import os
import re
import subprocess
import sys
import traceback
from collections import defaultdict, Counter, deque
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path.cwd()

OUTPUT = (
ROOT
/ "data"
/ "audit"
/ "phase_2_runtime_truth"
)

OUTPUT.mkdir(
parents=True,
exist_ok=True,
)

# ============================================================

CONFIGURATION

# ============================================================

EXCLUDED_DIRS = {
".git",
"pycache",
".pytest_cache",
".mypy_cache",
".ruff_cache",
".venv",
"venv",
"env",
"node_modules",
"data",
"backups",
"checkpoints",
}

PRODUCTION_ENTRYPOINTS = [
"activate_digital_todd.py",
"run_digital_todd.py",
]

PRIMARY_RUNTIME_MODULES = [
"runtime.conversation.engine",
"runtime.digital_todd_runtime",
]

COGNITIVE_TARGETS = [
"core.cognitive_os.adaptive_orchestrator",
"core.cognitive_os.orchestrator",
"core.cognitive_os.semantic_orchestrator",
"core.cognitive_os.grounded_orchestrator",
"core.cognitive_os.kernel",
"core.cognition.cognitive_loop",
"core.cognition.module_coordinator",
"core.cognition.hypothesis_engine",
"core.cognition.knowledge_assimilator",
"core.cognition.hypothesis_evolution",
"core.intelligence.cognitive_router",
"core.intelligence.todd_brain",
"core.intelligence.model_bridge",
]

RESPONSE_TARGETS = [
"core.communication.language_engine",
"core.communication.response_intelligence",
"core.communication.explanation_engine",
"core.communication.report_engine",
"core.conversation.conversation_manager",
"core.conversation.response_formatter",
"core.conversation.response_synthesizer",
]

MEMORY_TARGETS = [
"core.memory.memory_engine",
"core.memory.context_manager",
"core.memory.persistent_memory",
"core.conversation.dialogue_memory",
]

KNOWLEDGE_TARGETS = [
"core.knowledge.knowledge_engine",
"core.knowledge.graph.knowledge_graph",
"core.knowledge.entities.entity_registry",
"core.knowledge_learning.learning_processor",
"core.knowledge_learning.verification_engine",
"core.knowledge_library.library_runtime",
]

LEARNING_TARGETS = [
"core.learning.adaptive_learning",
"core.learning.evaluator",
"core.learning.improvement_engine",
"core.learning.action_engine",
"core.autonomous_evolution.evolution_engine",
]

TRADING_TARGETS = [
"core.trading.digital_todd_trading_intelligence",
"core.trading.trading_conversation",
"core.trading.trading_conversation_engine",
"core.decision.trading_brain",
"engines.bstm_x",
"engines.bstm_x.core.bstm_engine",
"engines.bstm_x.core.decision_engine",
"engines.bstm_x.core.analysis_modules",
"engines.bstm_x.core.reasoning",
"engines.bstm_x.core.risk_engine",
"engines.bstm_x.core.validation_engine",
]

PERSISTENCE_PATTERNS = [
"json",
"jsonl",
"sqlite",
"pickle",
"shelve",
"open(",
"write_text",
"write_bytes",
"dump(",
"dumps(",
"append(",
]

# ============================================================

UTILITIES

# ============================================================

def now():
return datetime.now(timezone.utc).isoformat()

def rel(path):
try:
return str(path.relative_to(ROOT))
except Exception:
return str(path)

def safe_read(path):
try:
return path.read_text(
encoding="utf-8",
errors="replace",
)
except Exception:
return ""

def write_json(name, data):
path = OUTPUT / name

path.write_text(
    json.dumps(
        data,
        indent=2,
        ensure_ascii=False,
        default=str,
    ),
    encoding="utf-8",
)

return path

def write_text(name, text):
path = OUTPUT / name

path.write_text(
    text,
    encoding="utf-8",
)

return path

def module_name_from_path(path):
try:
relative = path.relative_to(ROOT)
except Exception:
return None

parts = list(relative.parts)

if not parts:
    return None

if parts[-1].endswith(".py"):
    parts[-1] = parts[-1][:-3]

if parts[-1] == "__init__":
    parts = parts[:-1]

if not parts:
    return None

return ".".join(parts)

def is_excluded(path):
return any(
part in EXCLUDED_DIRS
for part in path.parts
)

def python_files():
result = []

for path in ROOT.rglob("*.py"):
    if is_excluded(path):
        continue

    result.append(path)

return sorted(result)

def all_module_map():
mapping = {}

for path in python_files():
    module = module_name_from_path(path)

    if module:
        mapping[module] = path

return mapping

def source_contains(path, pattern):
source = safe_read(path)

try:
    return bool(
        re.search(
            pattern,
            source,
            re.MULTILINE,
        )
    )
except Exception:
    return False

# ============================================================

AST EXTRACTION

# ============================================================

def parse_ast(path):
source = safe_read(path)

try:
    return ast.parse(
        source,
        filename=str(path),
    )
except Exception:
    return None

def extract_imports(path):
tree = parse_ast(path)

result = []

if tree is None:
    return result

for node in ast.walk(tree):

    if isinstance(node, ast.Import):

        for alias in node.names:
            result.append({
                "type": "import",
                "module": alias.name,
                "name": alias.name,
                "line": node.lineno,
            })

    elif isinstance(node, ast.ImportFrom):

        result.append({
            "type": "from_import",
            "module": node.module or "",
            "names": [
                alias.name
                for alias in node.names
            ],
            "level": node.level,
            "line": node.lineno,
        })

return result

def extract_definitions(path):
tree = parse_ast(path)

result = {
    "classes": [],
    "functions": [],
    "methods": [],
}

if tree is None:
    return result

for node in ast.walk(tree):

    if isinstance(
        node,
        ast.ClassDef,
    ):
        result["classes"].append({
            "name": node.name,
            "line": node.lineno,
        })

        for child in node.body:

            if isinstance(
                child,
                (
                    ast.FunctionDef,
                    ast.AsyncFunctionDef,
                ),
            ):
                result["methods"].append({
                    "class": node.name,
                    "name": child.name,
                    "line": child.lineno,
                })

    elif isinstance(
        node,
        (
            ast.FunctionDef,
            ast.AsyncFunctionDef,
        ),
    ):
        result["functions"].append({
            "name": node.name,
            "line": node.lineno,
        })

return result

def extract_calls(path):
tree = parse_ast(path)

calls = []

if tree is None:
    return calls

for node in ast.walk(tree):

    if not isinstance(
        node,
        ast.Call,
    ):
        continue

    try:

        if isinstance(
            node.func,
            ast.Name,
        ):
            target = node.func.id

        elif isinstance(
            node.func,
            ast.Attribute,
        ):
            target = ast.unparse(
                node.func
            )

        else:
            target = "<unknown>"

    except Exception:
        target = "<unknown>"

    calls.append({
        "target": target,
        "line": getattr(
            node,
            "lineno",
            None,
        ),
    })

return calls

def extract_class_instantiations(path):
tree = parse_ast(path)

result = []

if tree is None:
    return result

for node in ast.walk(tree):

    if not isinstance(
        node,
        ast.Call,
    ):
        continue

    try:

        if isinstance(
            node.func,
            ast.Name,
        ):
            target = node.func.id

        elif isinstance(
            node.func,
            ast.Attribute,
        ):
            target = ast.unparse(
                node.func
            )

        else:
            continue

    except Exception:
        continue

    result.append({
        "target": target,
        "line": getattr(
            node,
            "lineno",
            None,
        ),
    })

return result

# ============================================================

SOURCE INVENTORY

# ============================================================

def build_source_inventory():

modules = all_module_map()

inventory = []

for module, path in sorted(
    modules.items()
):

    inventory.append({
        "module": module,
        "path": rel(path),
        "imports": extract_imports(path),
        "definitions": extract_definitions(path),
        "calls": extract_calls(path),
        "instantiations": extract_class_instantiations(path),
    })

return inventory

# ============================================================

STATIC MODULE CONNECTIVITY

# ============================================================

def resolve_local_import(
imported,
known_modules,
):

if imported in known_modules:
    return imported

candidates = []

parts = imported.split(".")

for index in range(
    len(parts),
    0,
    -1,
):

    candidate = ".".join(
        parts[:index]
    )

    if candidate in known_modules:
        candidates.append(
            candidate
        )

if candidates:
    return max(
        candidates,
        key=len,
    )

return None

def build_static_graph(
inventory,
):

known_modules = {
    item["module"]
    for item in inventory
}

graph = defaultdict(set)

reverse = defaultdict(set)

for item in inventory:

    source = item["module"]

    for import_record in item["imports"]:

        if import_record["type"] == "import":

            target = resolve_local_import(
                import_record["module"],
                known_modules,
            )

            if target:
                graph[source].add(
                    target
                )

                reverse[target].add(
                    source
                )

        else:

            target = resolve_local_import(
                import_record["module"],
                known_modules,
            )

            if target:
                graph[source].add(
                    target
                )

                reverse[target].add(
                    source
                )

return (
    {
        key: sorted(value)
        for key, value in graph.items()
    },
    {
        key: sorted(value)
        for key, value in reverse.items()
    },
)

# ============================================================

TARGET STATUS

# ============================================================

def target_module_match(
target,
known_modules,
):

if target in known_modules:
    return target

candidates = [
    module
    for module in known_modules
    if module.startswith(
        target + "."
    )
    or target.startswith(
        module + "."
    )
]

if candidates:
    return sorted(
        candidates,
        key=len,
    )[0]

return None

def analyse_target_group(
targets,
known_modules,
graph,
reverse,
):

result = []

for target in targets:

    resolved = target_module_match(
        target,
        known_modules,
    )

    if not resolved:

        result.append({
            "target": target,
            "exists": False,
            "status": "not_found",
            "incoming": [],
            "outgoing": [],
        })

        continue

    incoming = reverse.get(
        resolved,
        [],
    )

    outgoing = graph.get(
        resolved,
        [],
    )

    if incoming or outgoing:
        status = "statically_connected"
    else:
        status = "statically_isolated"

    result.append({
        "target": target,
        "resolved": resolved,
        "exists": True,
        "status": status,
        "incoming": sorted(
            incoming
        ),
        "outgoing": sorted(
            outgoing
        ),
    })

return result

# ============================================================

ENTRYPOINT DEEP TRACE

# ============================================================

def analyse_entrypoint(
path,
):

result = {
    "path": rel(path),
    "exists": path.exists(),
    "imports": [],
    "calls": [],
    "instantiations": [],
    "definitions": [],
    "source_size": 0,
}

if not path.exists():
    return result

source = safe_read(path)

result["source_size"] = len(
    source
)

result["imports"] = extract_imports(
    path
)

result["calls"] = extract_calls(
    path
)

result["instantiations"] = (
    extract_class_instantiations(
        path
    )
)

result["definitions"] = (
    extract_definitions(
        path
    )
)

return result

def build_entrypoint_report():

result = []

for entry in PRODUCTION_ENTRYPOINTS:

    path = ROOT / entry

    result.append(
        analyse_entrypoint(
            path
        )
    )

return result

# ============================================================

TEXT-LEVEL REFERENCE SEARCH

# ============================================================

def search_references(
target,
files,
):

references = []

patterns = [
    target,
    target.replace(
        ".",
        "/",
    ),
]

for path in files:

    source = safe_read(path)

    matched = False

    for pattern in patterns:

        if pattern in source:
            matched = True
            break

    if not matched:
        continue

    references.append({
        "file": rel(path),
        "module": module_name_from_path(
            path
        ),
    })

return references

def build_reference_report(
targets,
):

files = python_files()

report = []

for target in targets:

    report.append({
        "target": target,
        "references": search_references(
            target,
            files,
        ),
    })

return report

# ============================================================

RUNTIME SUBPROCESS PROBE

# ============================================================

def run_python_probe(
code,
timeout=30,
):

try:

    process = subprocess.run(
        [
            sys.executable,
            "-c",
            code,
        ],
        cwd=str(ROOT),
        capture_output=True,
        text=True,
        timeout=timeout,
    )

    return {
        "returncode": process.returncode,
        "stdout": process.stdout[-20000:],
        "stderr": process.stderr[-20000:],
        "timeout": False,
    }

except subprocess.TimeoutExpired as exc:

    return {
        "returncode": None,
        "stdout": (
            exc.stdout
            if isinstance(
                exc.stdout,
                str,
            )
            else ""
        ),
        "stderr": (
            exc.stderr
            if isinstance(
                exc.stderr,
                str,
            )
            else ""
        ),
        "timeout": True,
    }

except Exception as exc:

    return {
        "returncode": None,
        "stdout": "",
        "stderr": str(exc),
        "timeout": False,
    }

def probe_import(
module,
):

code = f"""

import importlib
import json
import traceback

result = {{
"module": {module!r},
"imported": False,
"error": None,
}}

try:
importlib.import_module(
{module!r}
)
result["imported"] = True
except Exception as exc:
result["error"] = {{
"type": type(exc).name,
"message": str(exc),
}}

print(
json.dumps(
result
)
)
"""

return run_python_probe(
    code
)

def probe_module_imports(
targets,
):

results = []

for target in targets:

    result = probe_import(
        target
    )

    parsed = None

    for line in reversed(
        result["stdout"].splitlines()
    ):

        try:
            parsed = json.loads(
                line
            )
            break
        except Exception:
            continue

    results.append({
        "target": target,
        "probe": result,
        "parsed": parsed,
    })

return results

# ============================================================

CONSTRUCTOR PROBING

# ============================================================

def probe_class_constructor(
module,
class_name,
):

code = f"""

import importlib
import json
import traceback

result = {{
"module": {module!r},
"class": {class_name!r},
"imported": False,
"constructed": False,
"error": None,
}}

try:

mod = importlib.import_module(
    {module!r}
)

result["imported"] = True

cls = getattr(
    mod,
    {class_name!r},
)

try:

    instance = cls()

    result["constructed"] = True

    result["instance_type"] = (
        type(instance).__name__
    )

except TypeError as exc:

    result["constructor_requires_arguments"] = True
    result["error"] = {{
        "type": type(exc).__name__,
        "message": str(exc),
    }}

except Exception as exc:

    result["error"] = {{
        "type": type(exc).__name__,
        "message": str(exc),
    }}

except Exception as exc:

result["error"] = {{
    "type": type(exc).__name__,
    "message": str(exc),
}}

print(
json.dumps(
result,
default=str,
)
)
"""

return run_python_probe(
    code
)

def discover_named_classes(
inventory,
target_modules,
):

result = []

for item in inventory:

    module = item["module"]

    if not any(
        module == target
        or module.startswith(
            target + "."
        )
        for target in target_modules
    ):
        continue

    for cls in item[
        "definitions"
    ]["classes"]:

        result.append({
            "module": module,
            "class": cls["name"],
        })

return result

def build_constructor_report(
inventory,
):

targets = (
    COGNITIVE_TARGETS
    + RESPONSE_TARGETS
    + MEMORY_TARGETS
    + KNOWLEDGE_TARGETS
    + LEARNING_TARGETS
    + TRADING_TARGETS
)

classes = discover_named_classes(
    inventory,
    targets,
)

results = []

for item in classes:

    probe = probe_class_constructor(
        item["module"],
        item["class"],
    )

    results.append({
        **item,
        "probe": probe,
    })

return results

# ============================================================

PERSISTENCE TRACE

# ============================================================

def analyse_persistence(
inventory,
):

findings = []

for item in inventory:

    path = ROOT / item["module"].replace(
        ".",
        "/",
    )

    path_py = Path(
        str(path) + ".py"
    )

    if path_py.exists():
        path = path_py

    source = safe_read(
        path
    )

    matches = []

    for pattern in PERSISTENCE_PATTERNS:

        if pattern in source:
            matches.append(
                pattern
            )

    if matches:

        findings.append({
            "module": item["module"],
            "path": rel(path),
            "persistence_signals": sorted(
                set(matches)
            ),
        })

return findings

# ============================================================

FUNCTIONAL PATH CLASSIFICATION

# ============================================================

def classify_component_status(
target,
static_status,
references,
constructor_records,
):

ref_count = len(
    references
)

constructed = [
    item
    for item in constructor_records
    if item["module"] == target
    and item["probe"].get(
        "parsed",
        {},
    )
    and item["probe"][
        "parsed"
    ].get(
        "constructed"
    )
]

if constructed:
    return "runtime_constructable"

if ref_count > 0:
    return "referenced_but_runtime_unverified"

if static_status == "statically_connected":
    return "statically_connected_not_runtime_verified"

if static_status == "statically_isolated":
    return "isolated"

return "unknown"

def build_component_status(
groups,
graph,
reverse,
constructor_records,
):

known_modules = set(
    graph.keys()
)

known_modules.update(
    reverse.keys()
)

result = []

for group_name, targets in groups.items():

    group_analysis = (
        analyse_target_group(
            targets,
            known_modules,
            graph,
            reverse,
        )
    )

    for item in group_analysis:

        target = item["target"]

        resolved = item.get(
            "resolved"
        )

        references = []

        if resolved:
            references = (
                search_references(
                    resolved,
                    python_files(),
                )
            )

        status = classify_component_status(
            target=resolved or target,
            static_status=item[
                "status"
            ],
            references=references,
            constructor_records=constructor_records,
        )

        result.append({
            "group": group_name,
            "target": target,
            "resolved": resolved,
            "static_status": item[
                "status"
            ],
            "functional_status": status,
            "reference_count": len(
                references
            ),
            "references": references[:50],
            "incoming": item.get(
                "incoming",
                [],
            ),
            "outgoing": item.get(
                "outgoing",
                [],
            ),
        })

return result

# ============================================================

PRODUCTION PATH INFERENCE

# ============================================================

def build_production_path(
graph,
reverse,
):

roots = []

for entry in PRODUCTION_ENTRYPOINTS:

    module = entry.replace(
        ".py",
        "",
    )

    roots.append(
        module
    )

known = set(
    graph.keys()
)

known.update(
    reverse.keys()
)

resolved_roots = []

for root in roots:

    matches = [
        module
        for module in known
        if module == root
        or module.startswith(
            root + "."
        )
    ]

    if matches:
        resolved_roots.extend(
            matches
        )

reachable = set()

queue = deque(
    resolved_roots
)

while queue:

    current = queue.popleft()

    if current in reachable:
        continue

    reachable.add(
        current
    )

    for dep in graph.get(
        current,
        [],
    ):

        if dep not in reachable:
            queue.append(
                dep
            )

return {
    "roots": sorted(
        resolved_roots
    ),
    "reachable_count": len(
        reachable
    ),
    "reachable_modules": sorted(
        reachable
    ),
}

# ============================================================

IMPORTANT CONNECTION ANALYSIS

# ============================================================

def analyse_critical_connections(
graph,
reverse,
):

critical_pairs = [

    (
        "runtime.conversation.engine",
        "core.conversation.conversation_manager",
    ),

    (
        "runtime.conversation.engine",
        "core.cognitive_os.adaptive_orchestrator",
    ),

    (
        "core.cognitive_os.adaptive_orchestrator",
        "core.intelligence.cognitive_router",
    ),

    (
        "core.intelligence.cognitive_router",
        "core.intelligence.model_bridge",
    ),

    (
        "core.intelligence.model_bridge",
        "core.communication.response_intelligence",
    ),

    (
        "core.communication.response_intelligence",
        "core.conversation.response_synthesizer",
    ),

    (
        "core.conversation.response_synthesizer",
        "core.memory.memory_engine",
    ),

    (
        "core.trading.digital_todd_trading_intelligence",
        "engines.bstm_x",
    ),

    (
        "engines.bstm_x",
        "engines.bstm_x.core.decision_engine",
    ),

    (
        "engines.bstm_x.core.decision_engine",
        "engines.bstm_x.core.risk_engine",
    ),

    (
        "engines.bstm_x.core.risk_engine",
        "engines.bstm_x.core.validation_engine",
    ),
]

results = []

for source, target in critical_pairs:

    direct = target in graph.get(
        source,
        [],
    )

    reverse_direct = source in reverse.get(
        target,
        [],
    )

    results.append({
        "source": source,
        "target": target,
        "direct_import_connection": direct,
        "reverse_graph_confirmation": reverse_direct,
        "status": (
            "directly_connected"
            if direct
            else "not_directly_connected"
        ),
    })

return results

# ============================================================

RUNTIME TRACE REPORT

# ============================================================

def build_runtime_trace_report(
entrypoints,
import_probes,
constructor_report,
component_status,
critical_connections,
):

return {
    "entrypoints": entrypoints,
    "import_probes": import_probes,
    "constructor_probes": constructor_report,
    "component_status": component_status,
    "critical_connections": critical_connections,
}

# ============================================================

RISK MODEL

# ============================================================

def build_risks(
component_status,
critical_connections,
constructor_report,
):

risks = []

isolated = [
    item
    for item in component_status
    if item["functional_status"]
    == "isolated"
]

if isolated:

    risks.append({
        "severity": "high",
        "type": "isolated_components",
        "count": len(
            isolated
        ),
        "finding": (
            "Architectural components exist "
            "but have no meaningful static or "
            "reference connectivity."
        ),
        "targets": [
            item["target"]
            for item in isolated[:50]
        ],
    })

missing_connections = [
    item
    for item in critical_connections
    if not item[
        "direct_import_connection"
    ]
]

if missing_connections:

    risks.append({
        "severity": "high",
        "type": "critical_missing_connections",
        "count": len(
            missing_connections
        ),
        "finding": (
            "Expected architectural connections "
            "are not directly visible in the "
            "static import graph."
        ),
        "connections": missing_connections,
    })

failed_imports = []

for item in constructor_report:

    parsed = item[
        "probe"
    ].get(
        "parsed"
    )

    if parsed and parsed.get(
        "error"
    ):

        failed_imports.append({
            "module": item["module"],
            "class": item["class"],
            "error": parsed["error"],
        })

if failed_imports:

    risks.append({
        "severity": "high",
        "type": "constructor_or_import_failures",
        "count": len(
            failed_imports
        ),
        "finding": (
            "Important architectural classes "
            "could not be imported or safely "
            "constructed without arguments."
        ),
        "examples": failed_imports[:50],
    })

return risks

# ============================================================

SURGICAL NEXT-PHASE QUEUE

# ============================================================

def build_next_phase_queue(
risks,
critical_connections,
component_status,
):

queue = []

for item in critical_connections:

    if not item[
        "direct_import_connection"
    ]:

        queue.append({
            "priority": 1,
            "type": "trace_critical_connection",
            "source": item[
                "source"
            ],
            "target": item[
                "target"
            ],
            "action": (
                "Inspect constructors, dependency "
                "injection, dynamic imports, and "
                "runtime method calls before modifying code."
            ),
        })

for item in component_status:

    if item[
        "functional_status"
    ] == "isolated":

        queue.append({
            "priority": 1,
            "type": "isolated_component",
            "target": item[
                "target"
            ],
            "action": (
                "Determine whether component is "
                "legacy, experimental, dead code, "
                "or intended to be integrated."
            ),
        })

for risk in risks:

    if risk["type"] == (
        "constructor_or_import_failures"
    ):

        queue.append({
            "priority": 1,
            "type": "runtime_import_failure",
            "action": (
                "Repair import or constructor "
                "failure only after identifying "
                "the canonical runtime owner."
            ),
        })

return queue

# ============================================================

HUMAN REPORT

# ============================================================

def generate_text_report(
report,
):

lines = []

lines.append(
    "=" * 90
)

lines.append(
    "DIGITAL TODD — PHASE 2 RUNTIME TRUTH & FUNCTIONAL CONNECTIVITY AUDIT"
)

lines.append(
    "=" * 90
)

lines.append("")

lines.append(
    f"Audit time: {report['timestamp']}"
)

lines.append(
    f"Repository: {report['repository']}"
)

lines.append(
    "Read-only: YES"
)

lines.append("")

lines.append(
    "PRODUCTION ENTRYPOINTS"
)

lines.append(
    "-" * 90
)

for item in report[
    "runtime_trace"
]["entrypoints"]:

    lines.append(
        f"{item['path']} "
        f"exists={item['exists']} "
        f"size={item['source_size']}"
    )

lines.append("")

lines.append(
    "RUNTIME IMPORT PROBES"
)

lines.append(
    "-" * 90
)

for item in report[
    "runtime_trace"
]["import_probes"]:

    parsed = item.get(
        "parsed"
    )

    if parsed:

        lines.append(
            f"{item['target']} "
            f"imported={parsed.get('imported')} "
            f"error={parsed.get('error')}"
        )

    else:

        lines.append(
            f"{item['target']} "
            f"probe_output_unparsed"
        )

lines.append("")

lines.append(
    "CRITICAL ARCHITECTURAL CONNECTIONS"
)

lines.append(
    "-" * 90
)

for item in report[
    "runtime_trace"
]["critical_connections"]:

    status = (
        "CONNECTED"
        if item[
            "direct_import_connection"
        ]
        else "NOT DIRECTLY CONNECTED"
    )

    lines.append(
        f"[{status}] "
        f"{item['source']} "
        f"-> "
        f"{item['target']}"
    )

lines.append("")

lines.append(
    "COMPONENT FUNCTIONAL STATUS"
)

lines.append(
    "-" * 90
)

for item in report[
    "runtime_trace"
]["component_status"]:

    lines.append(
        f"[{item['functional_status']}] "
        f"{item['group']} "
        f"{item['target']} "
        f"references={item['reference_count']}"
    )

lines.append("")

lines.append(
    "PRODUCTION PATH"
)

lines.append(
    "-" * 90
)

path = report[
    "production_path"
]

lines.append(
    f"Roots: {len(path['roots'])}"
)

lines.append(
    f"Reachable modules: "
    f"{path['reachable_count']}"
)

lines.append("")

lines.append(
    "RISK FINDINGS"
)

lines.append(
    "-" * 90
)

if not report[
    "risks"
]:

    lines.append(
        "No high-level runtime risks detected."
    )

else:

    for risk in report[
        "risks"
    ]:

        lines.append(
            f"[{risk['severity'].upper()}] "
            f"{risk['type']} "
            f"count={risk['count']}"
        )

        lines.append(
            f"    {risk['finding']}"
        )

lines.append("")

lines.append(
    "NEXT SURGICAL AUDIT QUEUE"
)

lines.append(
    "-" * 90
)

for index, item in enumerate(
    report[
        "next_phase_queue"
    ],
    start=1,
):

    lines.append(
        f"{index}. "
        f"P{item['priority']} "
        f"[{item['type']}] "
        f"{item.get('target', '')}"
    )

    lines.append(
        f"   ACTION: "
        f"{item['action']}"
    )

lines.append("")

lines.append(
    "IMPORTANT"
)

lines.append(
    "-" * 90
)

lines.append(
    "Phase 2 is READ-ONLY."
)

lines.append(
    "No production source code was intentionally modified."
)

lines.append(
    "Runtime probes are diagnostic only."
)

lines.append(
    "A missing direct import does NOT automatically mean a component is broken."
)

lines.append(
    "Dynamic imports, dependency injection, factories, registries, and runtime dispatch must be checked before surgical changes."
)

lines.append("")

lines.append(
    "=" * 90
)

lines.append(
    "END PHASE 2 RUNTIME TRUTH AUDIT"
)

lines.append(
    "=" * 90
)

return "\n".join(
    lines
)

# ============================================================

MAIN

# ============================================================

def main():

started = now()

print()

print(
    "=" * 80
)

print(
    "DIGITAL TODD — PHASE 2 RUNTIME TRUTH AUDIT"
)

print(
    "=" * 80
)

print()

print(
    "Repository:",
    ROOT,
)

print(
    "Output:",
    OUTPUT,
)

print()

print(
    "[1/12] Building source inventory..."
)

inventory = build_source_inventory()

print(
    "       Modules:",
    len(
        inventory
    ),
)

print(
    "[2/12] Building static import graph..."
)

graph, reverse = build_static_graph(
    inventory
)

write_json(
    "runtime_import_trace.json",
    {
        "graph": graph,
        "reverse_graph": reverse,
    },
)

print(
    "[3/12] Analysing production entrypoints..."
)

entrypoints = (
    build_entrypoint_report()
)

print(
    "[4/12] Probing primary runtime imports..."
)

import_probes = probe_module_imports(
    PRIMARY_RUNTIME_MODULES
)

print(
    "[5/12] Discovering important architectural classes..."
)

constructor_report = (
    build_constructor_report(
        inventory
    )
)

write_json(
    "constructor_trace.json",
    constructor_report,
)

print(
    "[6/12] Analysing cognitive architecture..."
)

cognitive = analyse_target_group(
    COGNITIVE_TARGETS,
    set(graph.keys())
    | set(reverse.keys()),
    graph,
    reverse,
)

write_json(
    "cognitive_path.json",
    cognitive,
)

print(
    "[7/12] Analysing response architecture..."
)

response = analyse_target_group(
    RESPONSE_TARGETS,
    set(graph.keys())
    | set(reverse.keys()),
    graph,
    reverse,
)

write_json(
    "response_path.json",
    response,
)

print(
    "[8/12] Analysing trading architecture..."
)

trading = analyse_target_group(
    TRADING_TARGETS,
    set(graph.keys())
    | set(reverse.keys()),
    graph,
    reverse,
)

write_json(
    "trading_path.json",
    trading,
)

print(
    "[9/12] Analysing persistence architecture..."
)

persistence = analyse_persistence(
    inventory
)

write_json(
    "persistence_path.json",
    persistence,
)

print(
    "[10/12] Building functional component status..."
)

groups = {
    "cognition": COGNITIVE_TARGETS,
    "response": RESPONSE_TARGETS,
    "memory": MEMORY_TARGETS,
    "knowledge": KNOWLEDGE_TARGETS,
    "learning": LEARNING_TARGETS,
    "trading": TRADING_TARGETS,
}

component_status = (
    build_component_status(
        groups,
        graph,
        reverse,
        constructor_report,
    )
)

write_json(
    "component_status.json",
    component_status,
)

print(
    "[11/12] Tracing critical architectural connections..."
)

critical_connections = (
    analyse_critical_connections(
        graph,
        reverse,
    )
)

production_path = (
    build_production_path(
        graph,
        reverse,
    )
)

risks = build_risks(
    component_status,
    critical_connections,
    constructor_report,
)

next_phase_queue = (
    build_next_phase_queue(
        risks,
        critical_connections,
        component_status,
    )
)

runtime_trace = (
    build_runtime_trace_report(
        entrypoints,
        import_probes,
        constructor_report,
        component_status,
        critical_connections,
    )
)

report = {
    "audit_name": (
        "Digital Todd Phase 2 Runtime Truth "
        "and Functional Connectivity Audit"
    ),

    "version": "1.0",

    "timestamp": started,

    "repository": str(
        ROOT
    ),

    "read_only": True,

    "runtime_trace": runtime_trace,

    "production_path": production_path,

    "cognitive_path": cognitive,

    "response_path": response,

    "trading_path": trading,

    "persistence_path": persistence,

    "component_status": component_status,

    "risks": risks,

    "next_phase_queue": next_phase_queue,

    "completion": {
        "finished_at": now(),
        "status": "completed",
    },
}

print(
    "[12/12] Writing final reports..."
)

write_json(
    "runtime_truth_report.json",
    report,
)

write_text(
    "runtime_truth_report.txt",
    generate_text_report(
        report
    ),
)

manifest = {
    "audit": report[
        "audit_name"
    ],
    "version": report[
        "version"
    ],
    "timestamp": now(),
    "repository": str(
        ROOT
    ),
    "read_only": True,
    "outputs": sorted(
        path.name
        for path in OUTPUT.iterdir()
        if path.is_file()
    ),
}

write_json(
    "phase_2_manifest.json",
    manifest,
)

print()

print(
    "=" * 80
)

print(
    "PHASE 2 RUNTIME TRUTH AUDIT COMPLETE"
)

print(
    "=" * 80
)

print()

print(
    "Modules analysed:",
    len(
        inventory
    ),
)

print(
    "Runtime import probes:",
    len(
        import_probes
    ),
)

print(
    "Architectural classes probed:",
    len(
        constructor_report
    ),
)

print(
    "Critical connections:",
    len(
        critical_connections
    ),
)

print(
    "Runtime risks:",
    len(
        risks
    ),
)

print(
    "Next-phase queue:",
    len(
        next_phase_queue
    ),
)

print()

print(
    "REPORT:"
)

print(
    OUTPUT
    / "runtime_truth_report.txt"
)

print()

print(
    "=" * 80
)

if name == "main":
main()


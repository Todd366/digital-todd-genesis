#!/usr/bin/env python3
"""
DIGITAL TODD — PHASE 1 FULL SYSTEM AUDIT

Read-only structural, architectural, dependency, runtime-entrypoint,
connectivity, persistence, duplicate, reachability, and source-quality audit.

No production source code is intentionally modified.

Outputs:
  data/audit/phase_1_full_system_audit/audit_report.json
  data/audit/phase_1_full_system_audit/audit_report.txt
  data/audit/phase_1_full_system_audit/python_inventory.json
  data/audit/phase_1_full_system_audit/import_graph.json
  data/audit/phase_1_full_system_audit/runtime_entrypoints.json
  data/audit/phase_1_full_system_audit/connectivity_report.json
  data/audit/phase_1_full_system_audit/duplicate_candidates.json
  data/audit/phase_1_full_system_audit/suspicious_files.json
  data/audit/phase_1_full_system_audit/source_quality_signals.json
  data/audit/phase_1_full_system_audit/data_inventory.json
  data/audit/phase_1_full_system_audit/audit_manifest.json
"""

from __future__ import annotations

import ast
import hashlib
import json
import re
from collections import Counter, defaultdict, deque
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path.cwd()
OUTPUT = ROOT / "data" / "audit" / "phase_1_full_system_audit"
OUTPUT.mkdir(parents=True, exist_ok=True)


EXCLUDED_DIRS = {
    ".git",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".venv",
    "venv",
    "env",
    "node_modules",
}


BACKUP_MARKERS = (
    ".bak",
    ".backup",
    ".old",
    ".orig",
    "~",
)


GENERATED_MARKERS = (
    "audit_",
    "inspect_",
    "trace_",
    "repair_",
    "connect_",
    "install_",
    "upgrade_",
)


PRODUCTION_ENTRYPOINTS = [
    "activate_digital_todd.py",
    "run_digital_todd.py",
]


KNOWN_PRODUCTION_MODULES = [
    "activate_digital_todd",
    "runtime.conversation.engine",
    "runtime.digital_todd_runtime",
    "core.conversation.conversation_manager",
    "core.cognitive_os.adaptive_orchestrator",
    "core.todd.todd_core",
    "core.intelligence.model_bridge",
    "core.intelligence.cognitive_router",
    "core.intelligence.todd_brain",
    "core.communication.response_intelligence",
    "core.conversation.response_synthesizer",
    "core.memory.memory_engine",
    "core.knowledge.knowledge_engine",
    "core.knowledge.graph.knowledge_graph",
    "core.learning.adaptive_learning",
    "core.autonomy.autonomy_manager",
    "core.autonomous_evolution.evolution_engine",
    "core.trading.digital_todd_trading_intelligence",
    "engines.bstm_x",
]


CONNECTIVITY_TARGETS = [
    "core.todd.todd_core.DigitalTodd",
    "core.conversation.conversation_manager.ConversationManager",
    "core.cognitive_os.adaptive_orchestrator.AdaptiveGroundedOrchestrator",
    "runtime.conversation.engine",
    "runtime.digital_todd_runtime",
    "core.intelligence.model_bridge",
    "core.intelligence.cognitive_router",
    "core.intelligence.todd_brain",
    "core.communication.response_intelligence",
    "core.conversation.response_synthesizer",
    "core.memory.memory_engine",
    "core.memory.context_manager",
    "core.knowledge.knowledge_engine",
    "core.knowledge.graph.knowledge_graph",
    "core.learning.adaptive_learning",
    "core.autonomy.autonomy_manager",
    "core.autonomous_evolution.evolution_engine",
    "core.reality.prediction_engine",
    "core.reality.prediction_evaluator",
    "core.reality.prediction_resolver",
    "core.self_correction.correction_engine",
    "core.self_model.self_model",
    "core.trading.digital_todd_trading_intelligence",
    "engines.bstm_x",
]


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def write_json(name: str, data) -> Path:
    path = OUTPUT / name
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False, default=str),
        encoding="utf-8",
    )
    return path


def write_text(name: str, text: str) -> Path:
    path = OUTPUT / name
    path.write_text(text, encoding="utf-8")
    return path


def rel(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except Exception:
        return str(path)


def safe_read(path: Path) -> str:
    try:
        return path.read_text(
            encoding="utf-8",
            errors="replace",
        )
    except Exception:
        return ""


def sha256(path: Path):
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except Exception:
        return None


def module_name_from_path(path: Path):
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


def is_excluded(path: Path) -> bool:
    return any(part in EXCLUDED_DIRS for part in path.parts)


def classify_file(path: Path) -> str:
    name = path.name.lower()
    full = "/" + str(path).replace("\\", "/").lower() + "/"

    if any(marker in name for marker in BACKUP_MARKERS):
        return "backup_or_legacy"

    if any(marker in path.name for marker in GENERATED_MARKERS):
        return "audit_or_tooling"

    if "/tests/" in full or name.startswith("test_"):
        return "test"

    if "/checkpoints/" in full:
        return "checkpoint"

    if "/backups/" in full:
        return "backup_archive"

    if "/data/" in full:
        return "data_or_generated"

    if "/core/" in full:
        return "core"

    if "/runtime/" in full:
        return "runtime"

    if "/engines/" in full:
        return "engine"

    if "/interfaces/" in full:
        return "interface"

    if "/ingestion/" in full:
        return "ingestion"

    if "/processing/" in full:
        return "processing"

    if "/learning/" in full:
        return "learning"

    if "/backtesting/" in full:
        return "backtesting"

    if "/digital_todd/" in full:
        return "legacy_or_secondary_package"

    return "other"


def inventory_python_files():
    files = []

    for path in ROOT.rglob("*.py"):
        if is_excluded(path):
            continue

        try:
            stat = path.stat()
        except Exception:
            continue

        source = safe_read(path)

        files.append(
            {
                "path": rel(path),
                "module": module_name_from_path(path),
                "category": classify_file(path),
                "size_bytes": stat.st_size,
                "lines": source.count("\n") + (1 if source else 0),
                "sha256": sha256(path),
                "has_main_guard": (
                    "__name__" in source
                    and "__main__" in source
                ),
                "has_class": bool(
                    re.search(
                        r"^\s*class\s+\w+",
                        source,
                        re.MULTILINE,
                    )
                ),
                "has_function": bool(
                    re.search(
                        r"^\s*(async\s+)?def\s+\w+",
                        source,
                        re.MULTILINE,
                    )
                ),
            }
        )

    return sorted(
        files,
        key=lambda x: x["path"],
    )


def analyse_file(path: Path):
    source = safe_read(path)

    result = {
        "path": rel(path),
        "module": module_name_from_path(path),
        "imports": [],
        "from_imports": [],
        "classes": [],
        "functions": [],
        "async_functions": [],
        "constants": [],
        "errors": [],
    }

    try:
        tree = ast.parse(
            source,
            filename=str(path),
        )
    except Exception as exc:
        result["errors"].append(
            {
                "type": type(exc).__name__,
                "message": str(exc),
            }
        )
        return result

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                result["imports"].append(alias.name)

        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""

            if node.level:
                module = "." * node.level + module

            result["from_imports"].append(
                {
                    "module": module,
                    "names": [
                        alias.name
                        for alias in node.names
                    ],
                }
            )

        elif isinstance(node, ast.ClassDef):
            result["classes"].append(node.name)

        elif isinstance(node, ast.FunctionDef):
            result["functions"].append(node.name)

        elif isinstance(node, ast.AsyncFunctionDef):
            result["async_functions"].append(node.name)

        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if (
                    isinstance(target, ast.Name)
                    and target.id.isupper()
                ):
                    result["constants"].append(
                        target.id
                    )

    return result


def build_ast_inventory(files):
    analyses = []

    for item in files:
        path = ROOT / item["path"]

        if not path.exists():
            continue

        analyses.append(
            analyse_file(path)
        )

    return analyses


def resolve_local_module(
    import_name: str,
    known_modules: set,
):
    if not import_name:
        return None

    if import_name in known_modules:
        return import_name

    parts = import_name.split(".")
    candidates = []

    for i in range(
        len(parts),
        0,
        -1,
    ):
        candidate = ".".join(parts[:i])

        if candidate in known_modules:
            candidates.append(candidate)

    if candidates:
        return max(
            candidates,
            key=len,
        )

    return None


def build_import_graph(analyses):
    known_modules = {
        item["module"]
        for item in analyses
        if item.get("module")
    }

    graph = {}
    reverse = defaultdict(set)

    for item in analyses:
        module = item.get("module")

        if not module:
            continue

        dependencies = set()

        for imported in item["imports"]:
            resolved = resolve_local_module(
                imported,
                known_modules,
            )

            if (
                resolved
                and resolved != module
            ):
                dependencies.add(resolved)

        for entry in item["from_imports"]:
            imported = entry["module"].lstrip(".")

            resolved = resolve_local_module(
                imported,
                known_modules,
            )

            if (
                resolved
                and resolved != module
            ):
                dependencies.add(resolved)

        graph[module] = sorted(
            dependencies
        )

        for dep in dependencies:
            reverse[dep].add(module)

    return (
        graph,
        {
            key: sorted(value)
            for key, value in reverse.items()
        },
    )


def find_duplicate_candidates(files):
    by_hash = defaultdict(list)
    by_basename = defaultdict(list)

    for item in files:
        digest = item.get("sha256")

        if digest:
            by_hash[digest].append(
                item["path"]
            )

        by_basename[
            Path(item["path"]).name
        ].append(
            item["path"]
        )

    exact_duplicates = {
        digest: paths
        for digest, paths in by_hash.items()
        if len(paths) > 1
    }

    basename_duplicates = {
        name: paths
        for name, paths in by_basename.items()
        if len(paths) > 1
    }

    return {
        "exact_content_duplicates": exact_duplicates,
        "same_filename_multiple_locations": basename_duplicates,
    }


def find_cycles(graph):
    visited = set()
    active = set()
    cycles = []

    def dfs(node, stack):
        if node in active:
            if node in stack:
                index = stack.index(node)
                cycles.append(
                    stack[index:] + [node]
                )
            return

        if node in visited:
            return

        visited.add(node)
        active.add(node)

        for neighbour in graph.get(
            node,
            [],
        ):
            dfs(
                neighbour,
                stack + [neighbour],
            )

        active.remove(node)

    for node in graph:
        dfs(
            node,
            [node],
        )

    unique = []
    seen = set()

    for cycle in cycles:
        key = tuple(cycle)

        if key not in seen:
            seen.add(key)
            unique.append(cycle)

    return unique


def reachable_from(graph, roots):
    visited = set()
    queue = deque(roots)

    while queue:
        node = queue.popleft()

        if node in visited:
            continue

        visited.add(node)

        for dependency in graph.get(
            node,
            [],
        ):
            if dependency not in visited:
                queue.append(
                    dependency
                )

    return visited


def find_orphans(graph, analyses):
    known = {
        item.get("module")
        for item in analyses
        if item.get("module")
    }

    imported_by_anything = set()

    for dependencies in graph.values():
        imported_by_anything.update(
            dependencies
        )

    roots = {
        item.get("module")
        for item in analyses
        if (
            item.get("module")
            and (
                item["module"].split(".")[0]
                in {
                    "runtime",
                    "interfaces",
                    "activate_digital_todd",
                    "run_digital_todd",
                    "audit",
                }
                or item["module"]
                in KNOWN_PRODUCTION_MODULES
            )
        )
    }

    reachable = reachable_from(
        graph,
        roots,
    )

    return {
        "known_modules": sorted(
            known
        ),
        "roots": sorted(
            roots
        ),
        "reachable_from_roots": sorted(
            reachable
        ),
        "unreachable_modules": sorted(
            known - reachable
        ),
        "never_imported_modules": sorted(
            known
            - imported_by_anything
            - roots
        ),
    }


def analyse_entrypoint(path: Path):
    result = {
        "path": str(path),
        "exists": path.exists(),
        "imports": [],
        "classes": [],
        "functions": [],
        "instantiations": [],
        "errors": [],
    }

    if not path.exists():
        return result

    source = safe_read(path)

    try:
        tree = ast.parse(
            source,
            filename=str(path),
        )
    except Exception as exc:
        result["errors"].append(
            {
                "type": type(exc).__name__,
                "message": str(exc),
            }
        )
        return result

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                result["imports"].append(
                    alias.name
                )

        elif isinstance(
            node,
            ast.ImportFrom,
        ):
            result["imports"].append(
                node.module or ""
            )

        elif isinstance(
            node,
            ast.ClassDef,
        ):
            result["classes"].append(
                node.name
            )

        elif isinstance(
            node,
            (
                ast.FunctionDef,
                ast.AsyncFunctionDef,
            ),
        ):
            result["functions"].append(
                node.name
            )

        elif isinstance(
            node,
            ast.Call,
        ):
            if isinstance(
                node.func,
                ast.Name,
            ):
                result["instantiations"].append(
                    node.func.id
                )

            elif isinstance(
                node.func,
                ast.Attribute,
            ):
                try:
                    value = ast.unparse(
                        node.func
                    )
                except Exception:
                    value = node.func.attr

                result["instantiations"].append(
                    value
                )

    return result


def build_runtime_entrypoint_report():
    return {
        rel(ROOT / entry): analyse_entrypoint(
            ROOT / entry
        )
        for entry in PRODUCTION_ENTRYPOINTS
    }


def build_connectivity_report(
    graph,
    reverse,
    analyses,
):
    module_set = {
        item.get("module")
        for item in analyses
        if item.get("module")
    }

    report = []

    for target in CONNECTIVITY_TARGETS:
        module = target

        if target not in module_set:
            prefix_matches = [
                m
                for m in module_set
                if (
                    m == target
                    or m.startswith(
                        target + "."
                    )
                    or target.startswith(
                        m + "."
                    )
                )
            ]

            if prefix_matches:
                module = sorted(
                    prefix_matches,
                    key=len,
                )[0]

        exists = module in module_set

        incoming = sorted(
            reverse.get(
                module,
                set(),
            )
        )

        outgoing = sorted(
            graph.get(
                module,
                [],
            )
        )

        if not exists:
            status = "not_found"
        elif incoming or outgoing:
            status = "connected"
        else:
            status = "exists_but_isolated"

        report.append(
            {
                "requested_target": target,
                "resolved_module": (
                    module
                    if exists
                    else None
                ),
                "exists": exists,
                "incoming_connections": incoming,
                "outgoing_connections": outgoing,
                "incoming_count": len(
                    incoming
                ),
                "outgoing_count": len(
                    outgoing
                ),
                "connection_status": status,
            }
        )

    return report


def find_suspicious_files(files):
    suspicious = []

    for item in files:
        path = item["path"]
        name = Path(path).name.lower()
        category = item["category"]

        reasons = []

        if category in {
            "backup_or_legacy",
            "backup_archive",
        }:
            reasons.append(
                "backup_or_legacy_location"
            )

        if any(
            token in name
            for token in [
                "step1",
                "step2",
                "step3",
                "step4",
                "step5",
                "step6",
                "phase",
                "old",
                "backup",
                "repair",
                "install",
                "connect",
                "upgrade",
            ]
        ):
            reasons.append(
                "development_or_migration_artifact"
            )

        if item["lines"] == 0:
            reasons.append(
                "empty_python_file"
            )

        if item["lines"] > 3000:
            reasons.append(
                "very_large_module"
            )

        if (
            item["module"]
            and item["module"].startswith(
                "digital_todd"
            )
        ):
            reasons.append(
                "secondary_or_legacy_package_candidate"
            )

        if reasons:
            suspicious.append(
                {
                    "path": path,
                    "module": item.get(
                        "module"
                    ),
                    "reasons": reasons,
                }
            )

    return suspicious


def scan_source_quality(files):
    findings = []

    for item in files:
        path = ROOT / item["path"]

        if not path.exists():
            continue

        source = safe_read(path)
        signals = []

        if "TODO" in source:
            signals.append("TODO")

        if "FIXME" in source:
            signals.append("FIXME")

        if re.search(
            r"^\s*pass\s*(#.*)?$",
            source,
            re.MULTILINE,
        ):
            signals.append(
                "pass_statement"
            )

        if "NotImplementedError" in source:
            signals.append(
                "NotImplementedError"
            )

        if "except Exception:" in source:
            signals.append(
                "broad_exception_handler"
            )

        if re.search(
            r"^\s*except\s*:",
            source,
            re.MULTILINE,
        ):
            signals.append(
                "bare_exception_handler"
            )

        if "print(" in source:
            signals.append(
                "print_usage"
            )

        if signals:
            findings.append(
                {
                    "path": item["path"],
                    "module": item.get(
                        "module"
                    ),
                    "signals": sorted(
                        set(signals)
                    ),
                }
            )

    return findings


def inventory_data_layers():
    data_root = ROOT / "data"

    if not data_root.exists():
        return {
            "exists": False,
            "file_count": 0,
            "files": [],
        }

    records = []

    for path in data_root.rglob("*"):
        if not path.is_file():
            continue

        try:
            stat = path.stat()
        except Exception:
            continue

        records.append(
            {
                "path": rel(path),
                "extension": path.suffix.lower(),
                "size_bytes": stat.st_size,
                "modified": datetime.fromtimestamp(
                    stat.st_mtime,
                    timezone.utc,
                ).isoformat(),
            }
        )

    return {
        "exists": True,
        "file_count": len(records),
        "files": sorted(
            records,
            key=lambda x: x["path"],
        ),
    }


def build_layer_summary(files):
    counters = Counter(
        item["category"]
        for item in files
    )

    return {
        "counts_by_category": dict(
            counters
        ),
        "categories": {
            category: sorted(
                item["path"]
                for item in files
                if item["category"]
                == category
            )
            for category in sorted(
                counters
            )
        },
    }


def calculate_risk_scores(
    duplicate_report,
    cycles,
    orphan_report,
    connectivity,
    suspicious,
    quality,
):
    risks = []

    if duplicate_report[
        "exact_content_duplicates"
    ]:
        risks.append(
            {
                "severity": "medium",
                "area": "duplication",
                "finding": (
                    "Exact duplicate Python files detected."
                ),
                "count": len(
                    duplicate_report[
                        "exact_content_duplicates"
                    ]
                ),
            }
        )

    if cycles:
        risks.append(
            {
                "severity": "high",
                "area": "dependency_graph",
                "finding": (
                    "Circular dependency candidates detected."
                ),
                "count": len(cycles),
            }
        )

    if orphan_report[
        "unreachable_modules"
    ]:
        risks.append(
            {
                "severity": "medium",
                "area": "connectivity",
                "finding": (
                    "Modules exist but are unreachable from identified roots."
                ),
                "count": len(
                    orphan_report[
                        "unreachable_modules"
                    ]
                ),
            }
        )

    isolated = [
        item
        for item in connectivity
        if item["connection_status"]
        == "exists_but_isolated"
    ]

    missing = [
        item
        for item in connectivity
        if item["connection_status"]
        == "not_found"
    ]

    if isolated:
        risks.append(
            {
                "severity": "high",
                "area": "system_connectivity",
                "finding": (
                    "Important target modules appear isolated."
                ),
                "count": len(isolated),
            }
        )

    if missing:
        risks.append(
            {
                "severity": "high",
                "area": "system_connectivity",
                "finding": (
                    "Expected architectural targets were not found."
                ),
                "count": len(missing),
            }
        )

    if suspicious:
        risks.append(
            {
                "severity": "low",
                "area": "repository_hygiene",
                "finding": (
                    "Backup, migration, tooling, or legacy artifacts detected."
                ),
                "count": len(suspicious),
            }
        )

    if quality:
        risks.append(
            {
                "severity": "medium",
                "area": "source_quality",
                "finding": (
                    "Potential implementation-quality signals detected."
                ),
                "count": len(quality),
            }
        )

    return risks


def build_fix_queue(
    duplicate_report,
    cycles,
    orphan_report,
    connectivity,
    suspicious,
    quality,
):
    queue = []

    for cycle in cycles:
        queue.append(
            {
                "priority": 1,
                "type": "dependency_cycle",
                "target": cycle,
                "action": (
                    "Inspect cycle and remove unintended architectural recursion."
                ),
            }
        )

    for item in connectivity:
        if (
            item["connection_status"]
            == "exists_but_isolated"
        ):
            queue.append(
                {
                    "priority": 1,
                    "type": "isolated_core_component",
                    "target": item[
                        "requested_target"
                    ],
                    "action": (
                        "Trace intended producer/consumer path and establish the correct runtime connection."
                    ),
                }
            )

    for item in connectivity:
        if (
            item["connection_status"]
            == "not_found"
        ):
            queue.append(
                {
                    "priority": 1,
                    "type": "missing_expected_component",
                    "target": item[
                        "requested_target"
                    ],
                    "action": (
                        "Verify whether the component was renamed, replaced, duplicated, or never integrated."
                    ),
                }
            )

    for path in orphan_report[
        "never_imported_modules"
    ]:
        queue.append(
            {
                "priority": 2,
                "type": "never_imported_module",
                "target": path,
                "action": (
                    "Determine whether this module is intentionally standalone, legacy, dead code, or missing an integration point."
                ),
            }
        )

    for (
        digest,
        paths,
    ) in duplicate_report[
        "exact_content_duplicates"
    ].items():
        queue.append(
            {
                "priority": 2,
                "type": "exact_duplicate",
                "target": paths,
                "action": (
                    "Identify canonical implementation before deleting or consolidating duplicates."
                ),
            }
        )

    for item in quality:
        if (
            "NotImplementedError"
            in item["signals"]
        ):
            queue.append(
                {
                    "priority": 2,
                    "type": "unfinished_implementation",
                    "target": item["path"],
                    "action": (
                        "Verify whether the placeholder is reachable in production."
                    ),
                }
            )

    for item in suspicious:
        if (
            "secondary_or_legacy_package_candidate"
            in item["reasons"]
        ):
            queue.append(
                {
                    "priority": 3,
                    "type": "secondary_package",
                    "target": item["path"],
                    "action": (
                        "Compare against canonical runtime and determine whether it should remain, migrate, or be retired."
                    ),
                }
            )

    return sorted(
        queue,
        key=lambda item: (
            item["priority"],
            str(item["target"]),
        ),
    )


def generate_text_report(report):
    lines = []

    lines.append("=" * 90)
    lines.append(
        "DIGITAL TODD — PHASE 1 FULL SYSTEM AUDIT"
    )
    lines.append("=" * 90)
    lines.append("")
    lines.append(
        f"Audit time: {report['timestamp']}"
    )
    lines.append(
        f"Repository: {report['repository']}"
    )
    lines.append(
        f"Read-only: {report['read_only']}"
    )
    lines.append("")

    lines.append("SYSTEM INVENTORY")
    lines.append("-" * 90)
    lines.append(
        f"Python files: {report['inventory']['python_file_count']}"
    )
    lines.append(
        f"Modules analysed: {report['inventory']['module_count']}"
    )
    lines.append(
        f"Data files: {report['data']['file_count']}"
    )
    lines.append("")

    lines.append("LAYER COUNTS")
    lines.append("-" * 90)

    for key, value in sorted(
        report["layers"][
            "counts_by_category"
        ].items()
    ):
        lines.append(
            f"{key}: {value}"
        )

    lines.append("")

    lines.append("DEPENDENCY GRAPH")
    lines.append("-" * 90)
    lines.append(
        "Modules in graph: "
        + str(
            len(
                report[
                    "dependency_graph"
                ]["graph"]
            )
        )
    )
    lines.append(
        "Dependency cycles: "
        + str(
            len(
                report[
                    "dependency_graph"
                ]["cycles"]
            )
        )
    )

    if report[
        "dependency_graph"
    ]["cycles"]:
        lines.append("")
        lines.append("CYCLES:")

        for cycle in report[
            "dependency_graph"
        ]["cycles"][:50]:
            lines.append(
                "  -> ".join(cycle)
            )

    lines.append("")

    lines.append("REACHABILITY")
    lines.append("-" * 90)
    lines.append(
        "Reachable modules: "
        + str(
            len(
                report[
                    "reachability"
                ]["reachable_from_roots"]
            )
        )
    )
    lines.append(
        "Unreachable modules: "
        + str(
            len(
                report[
                    "reachability"
                ]["unreachable_modules"]
            )
        )
    )
    lines.append(
        "Never imported modules: "
        + str(
            len(
                report[
                    "reachability"
                ]["never_imported_modules"]
            )
        )
    )

    lines.append("")
    lines.append("CONNECTIVITY")
    lines.append("-" * 90)

    for item in report["connectivity"]:
        lines.append(
            f"[{item['connection_status'].upper():20}] "
            f"{item['requested_target']}"
        )

        if item[
            "incoming_connections"
        ]:
            lines.append(
                "    IN : "
                + ", ".join(
                    item[
                        "incoming_connections"
                    ][:10]
                )
            )

        if item[
            "outgoing_connections"
        ]:
            lines.append(
                "    OUT: "
                + ", ".join(
                    item[
                        "outgoing_connections"
                    ][:10]
                )
            )

    lines.append("")
    lines.append("RISK FINDINGS")
    lines.append("-" * 90)

    if not report["risks"]:
        lines.append(
            "No automated high-level risks detected."
        )
    else:
        for risk in report["risks"]:
            lines.append(
                f"[{risk['severity'].upper()}] "
                f"{risk['area']}: "
                f"{risk['finding']} "
                f"(count={risk['count']})"
            )

    lines.append("")
    lines.append("SURGICAL FIX QUEUE")
    lines.append("-" * 90)

    if not report["fix_queue"]:
        lines.append(
            "No automated surgical fixes proposed."
        )
    else:
        for index, item in enumerate(
            report["fix_queue"],
            start=1,
        ):
            lines.append(
                f"{index}. "
                f"P{item['priority']} "
                f"[{item['type']}] "
                f"{item['target']}"
            )
            lines.append(
                f"   ACTION: {item['action']}"
            )

    lines.append("")
    lines.append("IMPORTANT")
    lines.append("-" * 90)
    lines.append(
        "This Phase 1 audit is READ-ONLY."
    )
    lines.append(
        "No production source code was intentionally modified by this audit."
    )
    lines.append(
        "Findings must be verified before surgical fixes are applied."
    )
    lines.append("")
    lines.append("=" * 90)
    lines.append(
        "END PHASE 1 FULL SYSTEM AUDIT"
    )
    lines.append("=" * 90)

    return "\n".join(lines)


def main():
    started = now()

    print()
    print("=" * 80)
    print(
        "DIGITAL TODD — PHASE 1 FULL SYSTEM AUDIT"
    )
    print("=" * 80)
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
        "[1/12] Inventorying Python source files..."
    )
    files = inventory_python_files()

    write_json(
        "python_inventory.json",
        files,
    )

    print(
        "       Python files found:",
        len(files),
    )

    print(
        "[2/12] Parsing Python AST..."
    )
    analyses = build_ast_inventory(
        files
    )

    print(
        "       Modules analysed:",
        len(analyses),
    )

    print(
        "[3/12] Building import graph..."
    )
    graph, reverse = build_import_graph(
        analyses
    )

    write_json(
        "import_graph.json",
        {
            "graph": graph,
            "reverse_graph": reverse,
        },
    )

    print(
        "       Modules in graph:",
        len(graph),
    )

    print(
        "[4/12] Detecting dependency cycles..."
    )
    cycles = find_cycles(
        graph
    )

    print(
        "       Cycles found:",
        len(cycles),
    )

    print(
        "[5/12] Analysing reachability and orphan modules..."
    )
    orphan_report = find_orphans(
        graph,
        analyses,
    )

    print(
        "       Unreachable:",
        len(
            orphan_report[
                "unreachable_modules"
            ]
        ),
    )

    print(
        "[6/12] Analysing production entrypoints..."
    )
    entrypoints = build_runtime_entrypoint_report()

    write_json(
        "runtime_entrypoints.json",
        entrypoints,
    )

    print(
        "[7/12] Auditing architectural connectivity..."
    )
    connectivity = build_connectivity_report(
        graph,
        reverse,
        analyses,
    )

    write_json(
        "connectivity_report.json",
        connectivity,
    )

    print(
        "[8/12] Detecting duplicates and legacy candidates..."
    )
    duplicate_report = find_duplicate_candidates(
        files
    )
    suspicious = find_suspicious_files(
        files
    )

    write_json(
        "duplicate_candidates.json",
        duplicate_report,
    )

    write_json(
        "suspicious_files.json",
        suspicious,
    )

    print(
        "[9/12] Scanning source quality signals..."
    )
    quality = scan_source_quality(
        files
    )

    write_json(
        "source_quality_signals.json",
        quality,
    )

    print(
        "[10/12] Inventorying persistence and data layers..."
    )
    data_report = inventory_data_layers()

    write_json(
        "data_inventory.json",
        data_report,
    )

    print(
        "[11/12] Building risk model and surgical-fix queue..."
    )
    layers = build_layer_summary(
        files
    )

    risks = calculate_risk_scores(
        duplicate_report,
        cycles,
        orphan_report,
        connectivity,
        suspicious,
        quality,
    )

    fix_queue = build_fix_queue(
        duplicate_report,
        cycles,
        orphan_report,
        connectivity,
        suspicious,
        quality,
    )

    report = {
        "audit_name": (
            "Digital Todd Phase 1 Full System Audit"
        ),
        "version": "1.0",
        "timestamp": started,
        "repository": str(ROOT),
        "read_only": True,
        "inventory": {
            "python_file_count": len(
                files
            ),
            "module_count": len(
                analyses
            ),
        },
        "layers": layers,
        "dependency_graph": {
            "graph": graph,
            "reverse_graph": reverse,
            "cycles": cycles,
        },
        "reachability": orphan_report,
        "entrypoints": entrypoints,
        "connectivity": connectivity,
        "duplicates": duplicate_report,
        "suspicious_files": suspicious,
        "source_quality": quality,
        "data": data_report,
        "risks": risks,
        "fix_queue": fix_queue,
        "completion": {
            "finished_at": now(),
            "status": "completed",
        },
    }

    print(
        "[12/12] Writing final reports..."
    )

    write_json(
        "audit_report.json",
        report,
    )

    write_text(
        "audit_report.txt",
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
        "repository": str(ROOT),
        "read_only": True,
        "outputs": sorted(
            path.name
            for path in OUTPUT.iterdir()
            if path.is_file()
        ),
    }

    write_json(
        "audit_manifest.json",
        manifest,
    )

    print()
    print("=" * 80)
    print(
        "PHASE 1 AUDIT COMPLETE"
    )
    print("=" * 80)
    print()
    print(
        "Python files:",
        len(files),
    )
    print(
        "Modules analysed:",
        len(analyses),
    )
    print(
        "Dependency cycles:",
        len(cycles),
    )
    print(
        "Unreachable modules:",
        len(
            orphan_report[
                "unreachable_modules"
            ]
        ),
    )
    print(
        "Connectivity targets:",
        len(connectivity),
    )
    print(
        "High-level risks:",
        len(risks),
    )
    print(
        "Surgical fixes queued:",
        len(fix_queue),
    )
    print()
    print(
        "REPORT:"
    )
    print(
        OUTPUT / "audit_report.txt"
    )
    print()
    print(
        "JSON:"
    )
    print(
        OUTPUT / "audit_report.json"
    )
    print()
    print("=" * 80)


if __name__ == "__main__":
    main()


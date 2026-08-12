from __future__ import annotations

import ast
import json
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path.cwd()

EXCLUDED_DIRS = {
    ".git",
    "__pycache__",
    "venv",
    ".venv",
    "node_modules",
}

CATEGORY_KEYWORDS = {
    "engines": [
        "engine",
        "runtime",
        "pipeline",
        "loop",
        "orchestrator",
        "coordinator",
    ],
    "brains": [
        "brain",
        "intelligence",
        "cognitive",
        "thinking",
        "reasoning",
        "decision",
    ],
    "trading": [
        "trading",
        "trade",
        "market",
        "forex",
        "gold",
        "xau",
    ],
    "conversation": [
        "conversation",
        "chat",
        "dialogue",
        "response",
        "language",
        "communication",
    ],
    "memory": [
        "memory",
        "ledger",
        "knowledge",
        "state",
        "self_model",
        "reflection",
    ],
    "learning": [
        "learning",
        "learn",
        "research",
        "hypothesis",
        "evolution",
        "improvement",
    ],
    "autonomy": [
        "autonomous",
        "autonomy",
        "agent",
        "self_dialogue",
    ],
    "routing": [
        "router",
        "routing",
        "module_coordinator",
        "dispatcher",
    ],
}


def excluded(path: Path) -> bool:
    return any(
        part in EXCLUDED_DIRS
        for part in path.parts
    )


def classify_path(path: Path) -> list[str]:
    text = str(path).lower()

    categories = []

    for category, keywords in CATEGORY_KEYWORDS.items():
        if any(keyword in text for keyword in keywords):
            categories.append(category)

    if not categories:
        categories.append("other")

    return categories


def parse_python_file(path: Path) -> dict:
    result = {
        "path": str(path.relative_to(ROOT)),
        "classes": [],
        "functions": [],
        "imports": [],
        "errors": [],
    }

    try:
        source = path.read_text(
            encoding="utf-8",
            errors="replace",
        )

        tree = ast.parse(
            source,
            filename=str(path),
        )

    except Exception as exc:
        result["errors"].append(
            f"{type(exc).__name__}: {exc}"
        )
        return result

    for node in ast.walk(tree):

        if isinstance(node, ast.ClassDef):
            result["classes"].append({
                "name": node.name,
                "line": node.lineno,
            })

        elif isinstance(node, ast.FunctionDef):
            result["functions"].append({
                "name": node.name,
                "line": node.lineno,
            })

        elif isinstance(node, ast.AsyncFunctionDef):
            result["functions"].append({
                "name": node.name,
                "line": node.lineno,
                "async": True,
            })

        elif isinstance(node, ast.Import):
            for alias in node.names:
                result["imports"].append(
                    alias.name
                )

        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""

            for alias in node.names:
                result["imports"].append(
                    f"{module}.{alias.name}"
                )

    return result


def find_python_files() -> list[Path]:
    return sorted(
        path
        for path in ROOT.rglob("*.py")
        if not excluded(path)
    )


def build_inventory():

    python_files = find_python_files()

    files_by_category = defaultdict(list)

    python_details = []

    all_classes = []
    all_functions = []

    syntax_errors = []

    for path in python_files:

        categories = classify_path(path)

        relative = str(
            path.relative_to(ROOT)
        )

        for category in categories:
            files_by_category[
                category
            ].append(relative)

        details = parse_python_file(path)

        python_details.append(details)

        for cls in details["classes"]:
            all_classes.append({
                "file": relative,
                **cls,
            })

        for fn in details["functions"]:
            all_functions.append({
                "file": relative,
                **fn,
            })

        if details["errors"]:
            syntax_errors.append({
                "file": relative,
                "errors": details["errors"],
            })

    all_files = [
        str(path.relative_to(ROOT))
        for path in sorted(
            ROOT.rglob("*")
        )
        if path.is_file()
        and not excluded(path)
    ]

    extension_counts = Counter(
        path.suffix.lower() or "[no extension]"
        for path in ROOT.rglob("*")
        if path.is_file()
        and not excluded(path)
    )

    inventory = {
        "project_root": str(ROOT),

        "summary": {
            "total_files": len(all_files),
            "python_files": len(python_files),
            "python_classes": len(all_classes),
            "python_functions": len(all_functions),
            "syntax_error_files": len(
                syntax_errors
            ),
        },

        "file_extensions": dict(
            extension_counts
        ),

        "files_by_category": {
            category: sorted(files)
            for category, files
            in sorted(files_by_category.items())
        },

        "syntax_errors": syntax_errors,

        "python_files": python_details,

        "classes": all_classes,

        "functions": all_functions,

        "all_files": all_files,
    }

    return inventory


def print_report(inventory):

    summary = inventory["summary"]

    print()
    print("=" * 90)
    print("DIGITAL TODD GENESIS — SYSTEM INVENTORY")
    print("=" * 90)

    print()
    print("PROJECT ROOT:")
    print(inventory["project_root"])

    print()
    print("SUMMARY")
    print("-" * 90)

    for key, value in summary.items():
        print(
            f"{key}: {value}"
        )

    print()
    print("FILE EXTENSIONS")
    print("-" * 90)

    for extension, count in sorted(
        inventory["file_extensions"].items()
    ):
        print(
            f"{extension}: {count}"
        )

    print()
    print("CATEGORIES")
    print("-" * 90)

    for category, files in inventory[
        "files_by_category"
    ].items():

        print()
        print(
            f"[{category.upper()}] "
            f"{len(files)} files"
        )

        for file in files:
            print(
                f"  - {file}"
            )

    print()
    print("CLASSES / COMPONENTS")
    print("-" * 90)

    for item in inventory["classes"]:

        print(
            f"{item['file']}:{item['line']} "
            f"class {item['name']}"
        )

    print()
    print("SYNTAX ERRORS")
    print("-" * 90)

    if not inventory["syntax_errors"]:
        print(
            "No Python syntax errors detected."
        )

    else:

        for item in inventory[
            "syntax_errors"
        ]:

            print()
            print(
                item["file"]
            )

            for error in item["errors"]:
                print(
                    f"  {error}"
                )

    print()
    print("=" * 90)
    print("INVENTORY COMPLETE")
    print("=" * 90)


if __name__ == "__main__":

    inventory = build_inventory()

    output_path = (
        ROOT
        / "data"
        / "audit"
        / "system_inventory"
        / "digital_todd_system_inventory.json"
    )

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_path.write_text(
        json.dumps(
            inventory,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print_report(
        inventory
    )

    print()
    print(
        "Machine-readable inventory saved to:"
    )
    print(
        output_path
    )

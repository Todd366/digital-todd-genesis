from pathlib import Path
import ast
import csv

ROOT = Path(".").resolve()
OUT = ROOT / "data/audit/full_system_connectivity"
OUT.mkdir(parents=True, exist_ok=True)

TARGETS = [
    "run_digital_todd.py",
    "activate_digital_todd.py",
    "core/cognitive_os/adaptive_orchestrator.py",
    "core/todd/todd_core.py",
    "core/conversation/conversation_manager.py",
    "digital_todd/core/digital_todd.py",
]

rows = []

for target in TARGETS:
    path = ROOT / target

    if not path.exists():
        rows.append({
            "file": target,
            "type": "MISSING",
            "name": "",
            "line": "",
            "detail": "File not found",
        })
        continue

    try:
        source = path.read_text(
            encoding="utf-8",
            errors="replace",
        )
        tree = ast.parse(source, filename=target)
    except Exception as e:
        rows.append({
            "file": target,
            "type": "PARSE_ERROR",
            "name": "",
            "line": "",
            "detail": repr(e),
        })
        continue

    for node in ast.walk(tree):

        if isinstance(node, ast.ClassDef):
            rows.append({
                "file": target,
                "type": "CLASS",
                "name": node.name,
                "line": node.lineno,
                "detail": "",
            })

        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            rows.append({
                "file": target,
                "type": "FUNCTION",
                "name": node.name,
                "line": node.lineno,
                "detail": (
                    "async"
                    if isinstance(node, ast.AsyncFunctionDef)
                    else ""
                ),
            })

        elif isinstance(node, ast.Call):
            func = node.func

            if isinstance(func, ast.Name):
                name = func.id
            elif isinstance(func, ast.Attribute):
                name = func.attr
            else:
                name = ""

            if name:
                rows.append({
                    "file": target,
                    "type": "CALL",
                    "name": name,
                    "line": getattr(node, "lineno", ""),
                    "detail": "",
                })

        elif isinstance(node, ast.Import):
            for alias in node.names:
                rows.append({
                    "file": target,
                    "type": "IMPORT",
                    "name": alias.name,
                    "line": getattr(node, "lineno", ""),
                    "detail": "",
                })

        elif isinstance(node, ast.ImportFrom):
            rows.append({
                "file": target,
                "type": "IMPORT_FROM",
                "name": node.module or "",
                "line": getattr(node, "lineno", ""),
                "detail": ",".join(a.name for a in node.names),
            })

csv_path = OUT / "PRIMARY_RUNTIME_COMPONENTS.csv"

with csv_path.open(
    "w",
    newline="",
    encoding="utf-8",
) as f:
    fields = [
        "file",
        "type",
        "name",
        "line",
        "detail",
    ]

    writer = csv.DictWriter(
        f,
        fieldnames=fields,
    )

    writer.writeheader()
    writer.writerows(rows)

print("=" * 80)
print("PRIMARY RUNTIME COMPONENT ANALYSIS")
print("=" * 80)

for target in TARGETS:
    print()
    print("###", target)

    target_rows = [
        r for r in rows
        if r["file"] == target
    ]

    if not target_rows:
        print("NO DATA")
        continue

    for r in target_rows:
        if r["type"] in {
            "CLASS",
            "FUNCTION",
            "IMPORT",
            "IMPORT_FROM",
        }:
            print(
                f"{r['type']:15} "
                f"{r['name']} "
                f"(line {r['line']}) "
                f"{r['detail']}"
            )

print()
print("Report:")
print(csv_path)

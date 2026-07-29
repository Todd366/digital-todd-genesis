#!/usr/bin/env python3
"""Digital Todd — Q1-Q9 Baseline Audit. READ-ONLY. No files modified."""
import ast, json, subprocess, sys
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(".").resolve()
ENTRY_POINT = "run_digital_todd.py"

def sh(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True).stdout.strip()

def git_info():
    return {
        "commit": sh("git rev-parse HEAD"),
        "commit_short": sh("git rev-parse --short HEAD"),
        "branch": sh("git branch --show-current"),
        "commit_timestamp": sh("git log -1 --format=%cI"),
        "audit_run_at": datetime.now(timezone.utc).isoformat(),
    }

def git_tracked_files():
    return set(sh("git ls-files").splitlines())

def git_ignored_files():
    # Files present on disk but ignored by .gitignore
    all_py = set(str(p.relative_to(ROOT)) for p in ROOT.rglob("*.py") if ".git" not in p.parts)
    tracked = git_tracked_files()
    out = sh("git status --ignored --porcelain")
    ignored = set()
    for line in out.splitlines():
        if line.startswith("!! "):
            ignored.add(line[3:].strip())
    return ignored

def find_py_files():
    exclude_dirs = {".git", "__pycache__", "backups", ".pytest_cache"}
    files = []
    for p in ROOT.rglob("*.py"):
        if any(part in exclude_dirs for part in p.parts):
            continue
        files.append(p.relative_to(ROOT))
    return sorted(files)

def module_name(path: Path):
    parts = list(path.with_suffix("").parts)
    if parts and parts[-1] == "__init__":
        parts = parts[:-1]
    return ".".join(parts)

def parse_imports(filepath: Path):
    """Return set of imported module names (best-effort, absolute + relative)."""
    imports = set()
    try:
        src = filepath.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(src, filename=str(filepath))
    except Exception as e:
        return imports, f"PARSE_ERROR: {e}"
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.add(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                imports.add(node.module)
            elif node.level:  # relative import with no module e.g. "from . import x"
                imports.add("." * node.level)
    return imports, None

def build_module_index(py_files):
    """Map module dotted name -> file path, for local (repo-internal) modules."""
    index = {}
    for f in py_files:
        index[module_name(f)] = f
    return index

def resolve_local(imp, module_index):
    """Check if an import string refers to a module inside this repo."""
    if imp in module_index:
        return imp
    # try prefix match (e.g. "core.epistemic" matches "core.epistemic.learning"? no, reverse: check if imp is a package prefix)
    for mod in module_index:
        if mod == imp or mod.startswith(imp + "."):
            return mod if mod == imp else None
    return None

def main():
    report = {"git": git_info(), "root": str(ROOT)}

    py_files = find_py_files()
    tracked = git_tracked_files()
    ignored = git_ignored_files()

    module_index = build_module_index(py_files)

    file_records = {}
    import_graph = {}   # module -> set of LOCAL modules it imports
    external_imports = {}
    syntax_errors = {}

    for f in py_files:
        mod = module_name(f)
        imps, err = parse_imports(f)
        if err:
            syntax_errors[str(f)] = err
        local_imps = set()
        ext_imps = set()
        for i in imps:
            if i.startswith("."):
                local_imps.add(f"RELATIVE:{i}")
                continue
            resolved = resolve_local(i, module_index)
            if resolved:
                local_imps.add(resolved)
            elif i.split(".")[0] in ("core","runtime","interfaces","learning","processing","ingestion","tests"):
                local_imps.add(f"UNRESOLVED_LOCAL:{i}")
            else:
                ext_imps.add(i.split(".")[0])
        import_graph[mod] = sorted(local_imps)
        external_imports[mod] = sorted(ext_imps)
        file_records[str(f)] = {
            "module": mod,
            "tracked_by_git": str(f) in tracked,
            "git_ignored": str(f) in ignored,
            "size_lines": len(f.read_text(encoding="utf-8", errors="replace").splitlines()),
            "is_test": str(f).startswith("tests/"),
            "is_backup": f.suffix != ".py",  # shouldn't happen given glob, safety net
        }

    # Reachability BFS from entry point
    entry_mod = module_name(Path(ENTRY_POINT))
    reachable = set()
    frontier = [entry_mod] if entry_mod in import_graph else []
    # also seed with actual entry file even if module_name differs
    if entry_mod not in import_graph and Path(ENTRY_POINT).exists():
        import_graph.setdefault(entry_mod, [])
        imps, _ = parse_imports(Path(ENTRY_POINT))
        for i in imps:
            resolved = resolve_local(i, module_index)
            if resolved:
                import_graph[entry_mod].append(resolved)
        frontier = [entry_mod]

    while frontier:
        cur = frontier.pop()
        if cur in reachable:
            continue
        reachable.add(cur)
        for nxt in import_graph.get(cur, []):
            if nxt.startswith("RELATIVE:") or nxt.startswith("UNRESOLVED_LOCAL:"):
                continue
            if nxt not in reachable:
                frontier.append(nxt)

    # Orphaned = tracked, non-test .py files never reached and never imported by anything
    imported_by = {}
    for mod, deps in import_graph.items():
        for d in deps:
            if not d.startswith("RELATIVE:") and not d.startswith("UNRESOLVED_LOCAL:"):
                imported_by.setdefault(d, set()).add(mod)

    orphaned = []
    for f in py_files:
        mod = module_name(f)
        if file_records[str(f)]["is_test"]:
            continue
        if mod == entry_mod:
            continue
        if "__init__" in str(f):
            continue
        if mod not in reachable and mod not in imported_by:
            orphaned.append(str(f))

    # Orchestrator-specific comparison
    orch_files = [
        "core/cognitive_os/orchestrator.py",
        "core/cognitive_os/adaptive_orchestrator.py",
        "core/cognitive_os/grounded_orchestrator.py",
        "core/cognitive_os/semantic_orchestrator.py",
    ]
    orch_analysis = {}
    for of in orch_files:
        p = Path(of)
        if not p.exists():
            orch_analysis[of] = {"exists": False}
            continue
        mod = module_name(p)
        orch_analysis[of] = {
            "exists": True,
            "lines": file_records.get(of, {}).get("size_lines"),
            "reachable_from_entry_point": mod in reachable,
            "imported_by_local_modules": sorted(imported_by.get(mod, [])),
            "imports_from_other_orchestrators": [
                d for d in import_graph.get(mod, [])
                if any(o.replace(".py","").replace("/",".").endswith(d.split(".")[-1]) for o in orch_files if o != of)
            ],
        }

    # Tests: which modules do test files import (coverage proxy, not execution coverage)
    test_targets = {}
    for f in py_files:
        if file_records[str(f)]["is_test"]:
            mod = module_name(f)
            targets = [d for d in import_graph.get(mod, []) if not d.startswith(("RELATIVE:","UNRESOLVED_LOCAL:"))]
            test_targets[str(f)] = targets
    modules_touched_by_tests = set()
    for targets in test_targets.values():
        modules_touched_by_tests.update(targets)

    # Data directory: canonical (tracked) vs runtime-generated (ignored/untracked)
    data_files = []
    if Path("data").exists():
        for p in Path("data").rglob("*"):
            if p.is_file():
                rel = str(p)
                data_files.append({
                    "path": rel,
                    "tracked_by_git": rel in tracked,
                    "git_ignored": rel in ignored,
                })

    report["summary"] = {
        "total_py_files": len(py_files),
        "syntax_errors": len(syntax_errors),
        "reachable_from_entry_point": len(reachable),
        "orphaned_non_test_modules": len(orphaned),
        "test_files": sum(1 for v in file_records.values() if v["is_test"]),
        "data_files_total": len(data_files),
        "data_files_tracked": sum(1 for d in data_files if d["tracked_by_git"]),
        "data_files_ignored": sum(1 for d in data_files if d["git_ignored"]),
    }
    report["entry_point"] = {"file": ENTRY_POINT, "module": entry_mod}
    report["reachable_modules"] = sorted(reachable)
    report["orphaned_modules"] = sorted(orphaned)
    report["syntax_errors"] = syntax_errors
    report["orchestrator_analysis"] = orch_analysis
    report["test_targets"] = test_targets
    report["modules_touched_by_tests"] = sorted(modules_touched_by_tests)
    report["file_records"] = file_records
    report["data_files"] = data_files

    Path("audit_report.json").write_text(json.dumps(report, indent=2))

    # Markdown summary
    md = []
    md.append(f"# Digital Todd — Baseline Audit\n")
    md.append(f"**Commit:** `{report['git']['commit_short']}` ({report['git']['commit_timestamp']})")
    md.append(f"**Audit run:** {report['git']['audit_run_at']}\n")
    s = report["summary"]
    md.append("## Summary")
    md.append(f"- Total .py files: {s['total_py_files']}")
    md.append(f"- Syntax errors: {s['syntax_errors']}")
    md.append(f"- Reachable from `{ENTRY_POINT}`: {s['reachable_from_entry_point']} modules")
    md.append(f"- Orphaned (non-test, unreached, unimported): {s['orphaned_non_test_modules']}")
    md.append(f"- Test files: {s['test_files']}")
    md.append(f"- Data files: {s['data_files_total']} (tracked: {s['data_files_tracked']}, git-ignored: {s['data_files_ignored']})\n")

    md.append("## Orchestrator Comparison")
    for of, a in orch_analysis.items():
        if not a.get("exists"):
            md.append(f"- `{of}`: NOT FOUND")
            continue
        md.append(f"- `{of}` — {a['lines']} lines — reachable from entry point: **{a['reachable_from_entry_point']}** — imported by: {a['imported_by_local_modules'] or 'NOTHING'}")

    md.append("\n## Orphaned Modules (candidates for review)")
    for o in orphaned:
        md.append(f"- {o}")

    if syntax_errors:
        md.append("\n## Syntax Errors")
        for f, e in syntax_errors.items():
            md.append(f"- {f}: {e}")

    Path("audit_report.md").write_text("\n".join(md))

    print("Wrote audit_report.json and audit_report.md")
    print(f"\nCommit: {report['git']['commit_short']}")
    print(f"Reachable modules: {s['reachable_from_entry_point']}")
    print(f"Orphaned modules: {s['orphaned_non_test_modules']}")
    print("\n--- ORCHESTRATOR ANALYSIS ---")
    for of, a in orch_analysis.items():
        if a.get("exists"):
            print(f"{of}: {a['lines']} lines, reachable={a['reachable_from_entry_point']}, imported_by={a['imported_by_local_modules']}")

if __name__ == "__main__":
    main()

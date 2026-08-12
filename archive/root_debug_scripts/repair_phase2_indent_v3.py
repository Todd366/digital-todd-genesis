from pathlib import Path

src = Path("phase_2_runtime_truth_audit.py")
dst = Path("phase_2_runtime_truth_audit.py.repaired")

lines = src.read_text(encoding="utf-8").splitlines()

SECTION_HEADINGS = {
    "CONFIGURATION",
    "UTILITIES",
    "AST EXTRACTION",
    "RUNTIME ENTRYPOINT ANALYSIS",
    "RUNTIME IMPORT TRACE",
    "CONSTRUCTOR TRACE",
    "CALL SURFACE",
    "PRODUCTION PATH",
    "COMPONENT STATUS",
    "TRADING PATH",
    "RESPONSE PATH",
    "COGNITIVE PATH",
    "PERSISTENCE PATH",
    "REPORT GENERATION",
    "MAIN AUDIT",
    "SOURCE INVENTORY",
    "STATIC MODULE CONNECTIVITY",
}

out = []
indent = 0

for raw in lines:
    s = raw.strip()

    if not s:
        out.append("")
        continue

    # Repair malformed future import.
    if s == "from future import annotations":
        s = "from __future__ import annotations"

    # Repair section headings.
    if s in SECTION_HEADINGS:
        out.append("# " + s)
        continue

    # Repair separators.
    if s in {
        "============================================================",
        "---------------------------------------------------------------------------",
    }:
        out.append("# " + s)
        continue

    # Shebang.
    if s.startswith("#!"):
        out.append(s)
        continue

    # Comments.
    if s.startswith("#"):
        out.append("    " * indent + s if indent else s)
        continue

    # Top-level imports.
    if s.startswith(("from ", "import ")):
        indent = 0
        out.append(s)
        continue

    # Every function/class declaration is top-level.
    if s.startswith(("def ", "async def ", "class ")):
        indent = 0
        out.append(s)

        # If declaration ends with colon, its body starts one level in.
        if s.endswith(":"):
            indent = 1

        continue

    # These clauses align with the previous if/try/for block.
    if s.startswith(("elif ", "else:", "except", "finally:")):
        indent = max(indent - 1, 0)

    # A closing delimiter aligns with the expression's opening level.
    if s.startswith((")", "]", "}")):
        indent = max(indent - 1, 0)

    # Write current line.
    out.append("    " * indent + s)

    # Open nested blocks.
    if s.endswith(":") and not s.startswith(
        ("return ", "raise ", "yield ")
    ):
        # Don't treat dictionary keys as blocks.
        if not (
            s.startswith('"')
            or s.startswith("'")
            or s.startswith("f'")
            or s.startswith('f"')
        ):
            indent += 1

    # Dedent after simple terminal statements.
    if s.startswith(("return", "raise", "break", "continue", "pass")):
        # Do not immediately destroy function indentation.
        pass

dst.write_text(
    "\n".join(out) + "\n",
    encoding="utf-8",
)

print(f"Wrote {dst}")

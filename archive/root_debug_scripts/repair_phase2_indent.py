from pathlib import Path

src = Path("phase_2_runtime_truth_audit.py")
dst = Path("phase_2_runtime_truth_audit.py.repaired")

lines = src.read_text(encoding="utf-8").splitlines()

# Top-level declarations that terminate the previous function/block.
TOP_LEVEL_STARTS = (
    "def ",
    "async def ",
    "class ",
)

# These are known top-level section headings accidentally left as plain text.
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
inside_function = False

for line in lines:
    stripped = line.strip()

    if not stripped:
        out.append("")
        continue

    # Preserve comments and separators.
    if stripped.startswith("#"):
        out.append(line)
        continue

    # Section headings are comments, not Python statements.
    if stripped in SECTION_HEADINGS:
        out.append("# " + stripped)
        continue

    # A top-level function/class declaration.
    if stripped.startswith(TOP_LEVEL_STARTS):
        inside_function = True
        out.append(stripped)
        continue

    # Anything after a top-level declaration gets one base indent,
    # unless it is already a top-level import/global declaration.
    if inside_function:
        # These should remain top-level.
        if stripped.startswith((
            "from __future__ ",
            "import ",
        )):
            inside_function = False
            out.append(stripped)
            continue

        # Preserve existing relative indentation by adding exactly
        # one indentation level.
        out.append("    " + line)
    else:
        out.append(line)

dst.write_text("\n".join(out) + "\n", encoding="utf-8")
print(f"Wrote {dst}")

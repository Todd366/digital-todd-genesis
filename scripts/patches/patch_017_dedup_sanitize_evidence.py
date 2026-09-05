"""
Patch 017 -- sanitize and deduplicate in CognitiveWorkspace.add_evidence().

Patch 016 stops new polluted input from entering the pipeline,
but episodic_memory.jsonl already has near-duplicate and
control-character-polluted entries from past sessions (found
live: the same two raw messages appeared twice each in one
evidence list, one containing a literal ANSI escape sequence).
retrieve_relevant_knowledge() in core/cognitive_os/
semantic_orchestrator.py feeds these straight into
workspace.add_evidence() with no cleaning, and that same method
is the shared choke point for every evidence source (episodic
memory, knowledge graph, library evidence, epistemic learning) --
4 call sites across 3 files all route through it.

Fix: sanitize content (same control-char/ANSI strip as patch 016)
and skip appending if identical (source, content) already exists,
right in add_evidence() itself. Cleans up presentation of already-
polluted historical data for every caller, without needing to
touch or clean episodic_memory.jsonl directly.

Run from repo root:
    python3 patch_017_dedup_sanitize_evidence.py

Idempotent: safe to re-run.
"""

import pathlib
import sys
import py_compile

TARGET = pathlib.Path("core/cognitive_os/workspace/cognitive_workspace.py")

if not TARGET.exists():
    print(f"ERROR: {TARGET} not found. Run this from the repo root "
          f"(~/digital-todd-genesis).")
    sys.exit(1)

content = TARGET.read_text()

old = '''    def add_evidence(
        self,
        source,
        content,
        confidence
    ):

        self.evidence.append({

            "source":
                source,

            "content":
                content,

            "confidence":
                confidence
        })'''

new = '''    def add_evidence(
        self,
        source,
        content,
        confidence
    ):

        if isinstance(content, str):

            content = _EVIDENCE_CONTROL_CHAR_RE.sub(
                "", content
            ).strip()

            if not content:
                return

        for existing in self.evidence:

            if (
                existing.get("source") == source
                and existing.get("content") == content
            ):
                return

        self.evidence.append({

            "source":
                source,

            "content":
                content,

            "confidence":
                confidence
        })'''

if "_EVIDENCE_CONTROL_CHAR_RE" in content and "def add_evidence" in content and "for existing in self.evidence:" in content:
    print("SKIP: add_evidence() already sanitizes/dedups.")
elif content.count(old) == 1:
    content = content.replace(old, new, 1)

    # Add the module-level regex constant right after the imports.
    import_anchor = "from typing import Any, Dict, List" + chr(10)

    NL = chr(10)
    regex_lines = [
        "from typing import Any, Dict, List",
        "",
        "import re",
        "",
        "_EVIDENCE_CONTROL_CHAR_RE = re.compile(",
        "    r'\\x1b\\[[0-9;]*[A-Za-z]"
        "|[\\x00-\\x08\\x0b\\x0c\\x0e-\\x1f\\x7f]'",
        ")",
    ]
    regex_block = NL.join(regex_lines) + NL

    if content.count(import_anchor) != 1:
        print("ERROR: import anchor not found or not unique. "
              "Aborting -- no changes written.")
        sys.exit(1)

    content = content.replace(import_anchor, regex_block, 1)

    TARGET.write_text(content)
    print("OK: add_evidence() now sanitizes control chars and "
          "skips exact (source, content) duplicates.")
else:
    print("ERROR: add_evidence() anchor not found or not unique "
          "(file may already differ). Aborting -- no changes written.")
    sys.exit(1)

try:
    py_compile.compile(str(TARGET), doraise=True)
    print("OK: cognitive_workspace.py compiles cleanly after patch.")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR after patch:")
    print(e)
    sys.exit(1)

"""
Patch 011 -- skip knowledge-library index rebuild when nothing
new was ingested.

Found while verifying the knowledge-library retrieval pipeline
(which IS already wired into every conversation turn via
AdaptiveGroundedOrchestrator.cycle() -> synchronize_knowledge_library()
-> KnowledgeLibraryRuntime.synchronize() -- this was already
working, not a gap).

The gap: synchronize() unconditionally calls rebuild_index() on
EVERY conversational turn, even when ingest_new_documents() found
zero new files. Measured locally: rebuild_index() alone takes
~6x longer than the ingestion scan (0.109s vs 0.018s for 163
chunks / 11 documents on desktop-class hardware). On Todd's
memory-constrained phone -- where a single-slot inference fix
today took generation from 0.036 to 4.76 tok/s -- an unconditional
full TF-IDF rebuild plus rewriting a 1.2MB index JSON file on
every single message is real, unnecessary, recurring cost.

Fix: only rebuild when ingestion actually processed something
new. Same event, same result when documents actually change;
zero wasted work when they don't (the common case -- most turns,
Todd isn't dropping a new file into data/library/incoming/).

Run from repo root:
    python3 scripts/patches/patch_011_skip_unnecessary_reindex.py

Idempotent: safe to re-run.
"""

import pathlib
import sys
import py_compile

TARGET = pathlib.Path("core/knowledge_library/library_runtime.py")

if not TARGET.exists():
    print(f"ERROR: {TARGET} not found. Run this from the repo root "
          f"(~/digital-todd-genesis).")
    sys.exit(1)

content = TARGET.read_text()

old = '''    def synchronize(self):

        ingestion = (
            self.ingest_new_documents()
        )

        rebuild = (
            self.rebuild_index()
        )

        self.learning_cycles += 1

        return {

            "cycle":
                self.learning_cycles,

            "ingestion":
                ingestion,

            "rebuild":
                rebuild,

            "timestamp":
                self.timestamp()
        }'''

new = '''    def synchronize(self):

        ingestion = (
            self.ingest_new_documents()
        )

        if ingestion.get("ingested", 0) > 0:

            rebuild = (
                self.rebuild_index()
            )

        else:

            rebuild = {
                "timestamp": self.last_rebuild,
                "statistics": {
                    "skipped": True,
                    "reason": "no new documents ingested",
                },
            }

        self.learning_cycles += 1

        return {

            "cycle":
                self.learning_cycles,

            "ingestion":
                ingestion,

            "rebuild":
                rebuild,

            "timestamp":
                self.timestamp()
        }'''

if '"skipped": True' in content:
    print("SKIP: synchronize() already conditional.")
elif content.count(old) == 1:
    content = content.replace(old, new, 1)
    TARGET.write_text(content)
    print("OK: synchronize() now skips rebuild_index() when "
          "nothing new was ingested.")
else:
    print("ERROR: synchronize() anchor not found or not unique "
          "(file may already differ). Aborting -- no changes written.")
    sys.exit(1)

try:
    py_compile.compile(str(TARGET), doraise=True)
    print("OK: library_runtime.py compiles cleanly after patch.")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR after patch:")
    print(e)
    sys.exit(1)

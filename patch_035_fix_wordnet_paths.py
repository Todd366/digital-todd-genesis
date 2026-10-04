"""
Patch 035 -- fix the WordNet adapter's file-path naming mismatch.

Root cause, confirmed by direct inspection: the Open English
WordNet 2025 data is correctly extracted at
resources/normalized/oewn2025/oewn2025/ with real files
(index.noun, data.verb, index.adj, data.adv, etc. -- full words).
But WordNet._index_path() / _data_path() build paths as
f"index.{pos}" / f"data.{pos}" using the single-letter pos code
(n/v/a/s/r), producing index.n, data.v, etc. -- which don't exist.
_index_entries()/_read_synset() both silently `continue`/return
None when a path doesn't exist, so this never raised an exception
-- it just always returned empty results. That's exactly why the
tests failed with `assert [] ` instead of a crash: the data was
there the whole time, the code just never looked at the right
filenames.

The existing _POS dict (n->noun, v->verb, a->adjective, r->adverb)
is for DISPLAY (part_of_speech field), not file paths -- note it
maps "a" to "adjective" and "r" to "adverb", but the real files
are named .adj and .adv (abbreviated), so reusing _POS directly
would still be wrong. This adds a separate _FILE_SUFFIX mapping
specifically for path construction, matching the real file names
exactly as confirmed via directory listing.

Run from repo root:
    python3 patch_035_fix_wordnet_paths.py

Idempotent: safe to re-run.
"""

import pathlib
import sys
import py_compile

TARGET = pathlib.Path("core/knowledge/external/wordnet.py")

if not TARGET.exists():
    print(f"ERROR: {TARGET} not found. Run this from the repo "
          f"root (~/digital-todd-genesis).")
    sys.exit(1)

content = TARGET.read_text()

if "_FILE_SUFFIX" in content:
    print("SKIP: _FILE_SUFFIX mapping already present.")
    sys.exit(0)

old = '''_POS = {
    "n": "noun",
    "v": "verb",
    "a": "adjective",
    "s": "adjective_satellite",
    "r": "adverb",
}'''

new = '''_POS = {
    "n": "noun",
    "v": "verb",
    "a": "adjective",
    "s": "adjective_satellite",
    "r": "adverb",
}

# Real on-disk file suffixes for the Open English WordNet 2025
# WNDB data -- confirmed via direct directory listing. Distinct
# from _POS (which is for the human-readable part_of_speech
# field): "a"/"s" (adjective/adjective-satellite) both live in
# the same data.adj/index.adj files, and "r" (adverb) is
# abbreviated to .adv, not spelled out as .adverb.
_FILE_SUFFIX = {
    "n": "noun",
    "v": "verb",
    "a": "adj",
    "s": "adj",
    "r": "adv",
}'''

if content.count(old) != 1:
    print("ERROR: _POS dict anchor not found or not unique. "
          "Aborting -- no changes written.")
    sys.exit(1)

content = content.replace(old, new, 1)

old_index_path = '''    def _index_path(self, pos: str) -> Path:
        return self.root / f"index.{pos}"

    def _data_path(self, pos: str) -> Path:
        return self.root / f"data.{pos}"'''

new_index_path = '''    def _index_path(self, pos: str) -> Path:
        suffix = _FILE_SUFFIX.get(pos, pos)
        return self.root / f"index.{suffix}"

    def _data_path(self, pos: str) -> Path:
        suffix = _FILE_SUFFIX.get(pos, pos)
        return self.root / f"data.{suffix}"'''

if content.count(old_index_path) != 1:
    print("ERROR: _index_path/_data_path anchor not found or "
          "not unique. Aborting -- no changes written.")
    sys.exit(1)

content = content.replace(old_index_path, new_index_path, 1)

TARGET.write_text(content)
print("OK: fixed _index_path()/_data_path() to use real file "
      "suffixes (noun/verb/adj/adv) instead of raw single-letter "
      "pos codes.")

try:
    py_compile.compile(str(TARGET), doraise=True)
    print("OK: wordnet.py compiles cleanly after patch.")
except py_compile.PyCompileError as e:
    print("COMPILE ERROR after patch:")
    print(e)
    sys.exit(1)

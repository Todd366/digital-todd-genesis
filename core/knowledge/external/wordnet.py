"""
Local Open English WordNet adapter.

This module reads the WNDB-formatted Open English WordNet files
already stored under resources/normalized/oewn2025/.

External WordNet knowledge is reference material. It is deliberately
kept separate from Todd's learned knowledge, beliefs, hypotheses,
and experimental evidence.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional


_DEFAULT_ROOT = (
    Path(__file__).resolve().parents[3]
    / "resources"
    / "normalized"
    / "oewn2025"
    / "oewn2025"
)

_POS = {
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
}


@dataclass(frozen=True)
class WordNetSense:
    synset_id: str
    lemma: str
    part_of_speech: str
    gloss: str
    related: tuple[str, ...]
    source: str = "Open English WordNet"


class WordNet:
    """Read-only local adapter for WNDB WordNet files."""

    def __init__(self, root: Optional[str | Path] = None):
        self.root = Path(root) if root else _DEFAULT_ROOT

        if not self.root.exists():
            raise FileNotFoundError(
                f"WordNet resource directory not found: {self.root}"
            )

    def _index_path(self, pos: str) -> Path:
        suffix = _FILE_SUFFIX.get(pos, pos)
        return self.root / f"index.{suffix}"

    def _data_path(self, pos: str) -> Path:
        suffix = _FILE_SUFFIX.get(pos, pos)
        return self.root / f"data.{suffix}"

    def _normalise_pos(self, pos: Optional[str]) -> Optional[str]:
        if not pos:
            return None

        value = pos.strip().lower()

        aliases = {
            "noun": "n",
            "n": "n",
            "verb": "v",
            "v": "v",
            "adjective": "a",
            "adj": "a",
            "a": "a",
            "satellite": "s",
            "s": "s",
            "adverb": "r",
            "adv": "r",
            "r": "r",
        }

        return aliases.get(value)

    def _index_entries(
        self,
        word: str,
        pos: Optional[str] = None,
    ) -> list[tuple[str, str, str]]:
        """
        Return (synset_id, pos, lemma) entries from index files.

        WordNet index files contain one entry per lemma/POS and list
        the synset offsets belonging to that lexical item.
        """

        word = word.strip().lower().replace(" ", "_")
        wanted = self._normalise_pos(pos)

        positions = (
            [wanted]
            if wanted
            else ["n", "v", "a", "r"]
        )

        results: list[tuple[str, str, str]] = []

        for current_pos in positions:
            path = self._index_path(current_pos)

            if not path.exists():
                continue

            with path.open(
                "r",
                encoding="utf-8",
                errors="replace",
            ) as handle:

                for line in handle:
                    if not line or line.startswith(" "):
                        continue

                    parts = line.rstrip("\n").split()

                    if not parts:
                        continue

                    if parts[0] != word:
                        continue

                    # WNDB index format:
                    # lemma pos synset_cnt ptr_cnt ...
                    # followed by synset offsets.
                    try:
                        synset_count = int(parts[2])
                        pointer_count = int(parts[3])
                    except (IndexError, ValueError):
                        continue

                    # WNDB index format:
                    # lemma pos synset_cnt ptr_cnt
                    # pointer_symbols...
                    # sense_cnt tagsense_cnt
                    # synset_offsets...
                    offset_start = 4 + pointer_count + 2

                    offsets = parts[
                        offset_start:
                        offset_start + synset_count
                    ]

                    for offset in offsets:
                        results.append(
                            (
                                offset,
                                current_pos,
                                word,
                            )
                        )

                    break

        return results

    def _read_synset(
        self,
        offset: str,
        pos: str,
        requested_lemma: str,
    ) -> Optional[WordNetSense]:

        path = self._data_path(pos)

        if not path.exists():
            return None

        with path.open(
            "r",
            encoding="utf-8",
            errors="replace",
        ) as handle:

            for line in handle:
                if not line.startswith(offset + " "):
                    continue

                raw = line.rstrip("\n")

                if " | " in raw:
                    structural, gloss = raw.split(
                        " | ",
                        1,
                    )
                else:
                    structural = raw
                    gloss = ""

                parts = structural.split()

                if len(parts) < 5:
                    return None

                synset_pos = parts[2]

                try:
                    word_count_index = 3
                    word_count = int(parts[word_count_index], 16)
                except (IndexError, ValueError):
                    return None

                lemma_start = word_count_index + 1
                lemma_end = (
                    lemma_start + word_count * 2
                )

                lemmas: list[str] = []

                for index in range(
                    lemma_start,
                    min(lemma_end, len(parts)),
                    2,
                ):
                    lemmas.append(
                        parts[index].replace(
                            "_",
                            " ",
                        )
                    )

                pointers = parts[
                    lemma_end:
                ]

                related: list[str] = []

                # Preserve the raw semantic target references
                # rather than inventing relation semantics here.
                pointer_count = 0

                try:
                    pointer_count = int(
                        parts[4 + word_count * 2]
                    )
                except (IndexError, ValueError):
                    pointer_count = 0

                pointer_start = (
                    5 + word_count * 2
                )

                for index in range(
                    pointer_start,
                    pointer_start + pointer_count * 4,
                    4,
                ):
                    if index + 3 >= len(parts):
                        break

                    relation = parts[index]
                    target_offset = parts[index + 1]
                    target_pos = parts[index + 2]

                    related.append(
                        f"{relation}:{target_offset}:{target_pos}"
                    )

                return WordNetSense(
                    synset_id=f"{offset}-{synset_pos}",
                    lemma=requested_lemma.replace(
                        "_",
                        " ",
                    ),
                    part_of_speech=_POS.get(
                        synset_pos,
                        synset_pos,
                    ),
                    gloss=gloss,
                    related=tuple(related),
                )

        return None

    def lookup(
        self,
        word: str,
        pos: Optional[str] = None,
    ) -> list[dict]:
        """Return all WordNet senses for a lemma."""

        results: list[dict] = []

        for offset, current_pos, lemma in self._index_entries(
            word,
            pos,
        ):
            sense = self._read_synset(
                offset,
                current_pos,
                lemma,
            )

            if sense:
                results.append(
                    asdict(sense)
                )

        return results

    def synsets(
        self,
        word: str,
        pos: Optional[str] = None,
    ) -> list[str]:
        """Return stable WordNet synset identifiers."""

        return [
            item["synset_id"]
            for item in self.lookup(
                word,
                pos,
            )
        ]

    def definition(
        self,
        word: str,
        pos: Optional[str] = None,
    ) -> Optional[str]:
        """Return the first available WordNet definition."""

        results = self.lookup(
            word,
            pos,
        )

        if not results:
            return None

        return results[0]["gloss"]

    def provenance(self) -> dict:
        """Return explicit provenance for this external resource."""

        return {
            "source": "Open English WordNet",
            "resource": "English WordNet WNDB",
            "path": str(self.root),
            "local_only": True,
            "role": "external_reference_knowledge",
        }


_default_instance: Optional[WordNet] = None


def get_wordnet() -> WordNet:
    global _default_instance

    if _default_instance is None:
        _default_instance = WordNet()

    return _default_instance


def lookup(
    word: str,
    pos: Optional[str] = None,
) -> list[dict]:
    """Convenience function for local WordNet lookup."""

    return get_wordnet().lookup(
        word,
        pos,
    )

"""
Digital Todd Knowledge Library
Library Index and Knowledge Extraction Layer v1.0

Responsibilities:

- Load ingested documents
- Split large documents into bounded chunks
- Extract basic concepts
- Build searchable document metadata
- Search the library using token overlap
- Return relevant source material
- Preserve source provenance

This layer does not claim that retrieved text is true.
It provides source material and provenance for later
reasoning, grounding, learning, and self-correction.
"""

import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List
from core.paths import dt_path


_QUERY_STOPWORDS = {
    "what", "who", "when", "where", "why", "how", "which", "that",
    "this", "the", "and", "for", "are", "was", "were", "been",
    "being", "have", "has", "had", "does", "did", "doing", "can",
    "could", "will", "would", "should", "about", "with", "from",
    "your", "you", "tell", "explain", "know", "think", "want",
    "like", "just", "really", "much", "also", "some", "any",
    "let", "lets", "yeah", "yep", "okay", "hey", "hello", "please",
    "get", "got", "make", "made", "see", "look", "right", "now",
    "here", "there", "well", "good", "yes", "not", "but", "its",
}


class KnowledgeLibraryIndex:

    def __init__(
        self,
        library_index_path: str = (
            dt_path("data/library/library_index.json")
        ),
        knowledge_index_path: str = (
            dt_path("data/library/knowledge_index.json")
        ),
        chunk_size: int = 1200
    ):

        self.library_index_path = Path(
            library_index_path
        )

        self.knowledge_index_path = Path(
            knowledge_index_path
        )

        self.chunk_size = max(
            200,
            chunk_size
        )

        self.knowledge_index_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.index = self._load_index()

    def _timestamp(self):

        return datetime.now(
            timezone.utc
        ).isoformat()

    def _default_index(self):

        return {

            "documents": {},

            "chunks": {},

            "concepts": {},

            "last_rebuild": None,

            "total_chunks": 0,

            "total_concepts": 0
        }

    def _load_index(self):

        if not self.knowledge_index_path.exists():

            return self._default_index()

        try:

            with self.knowledge_index_path.open(
                "r",
                encoding="utf-8"
            ) as file:

                data = json.load(
                    file
                )

                default = (
                    self._default_index()
                )

                default.update(
                    data
                )

                return default

        except (
            json.JSONDecodeError,
            OSError
        ):

            return self._default_index()

    def _save_index(self):

        temporary = (
            self.knowledge_index_path.with_suffix(
                ".tmp"
            )
        )

        with temporary.open(
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                self.index,
                file,
                indent=2,
                ensure_ascii=False
            )

        temporary.replace(
            self.knowledge_index_path
        )

    def _load_library(self):

        if not self.library_index_path.exists():

            return {

                "documents": {}
            }

        try:

            with self.library_index_path.open(
                "r",
                encoding="utf-8"
            ) as file:

                return json.load(
                    file
                )

        except (
            json.JSONDecodeError,
            OSError
        ):

            return {

                "documents": {}
            }

    def _tokenize(
        self,
        text: str
    ):

        return [

            token.lower()

            for token in re.findall(
                r"[A-Za-z0-9_'-]+",
                text
            )

            if len(token) > 2

        ]

    def _extract_concepts(
        self,
        text: str
    ):

        stopwords = {

            "the",
            "and",
            "for",
            "that",
            "this",
            "with",
            "from",
            "into",
            "are",
            "was",
            "were",
            "have",
            "has",
            "had",
            "not",
            "but",
            "you",
            "your",
            "they",
            "their",
            "there",
            "then",
            "than",
            "what",
            "when",
            "where",
            "which",
            "while",
            "about",
            "would",
            "could",
            "should",
            "will",
            "can",
            "its",
            "it's",
            "also",
            "more",
            "some",
            "such"
        }

        tokens = self._tokenize(
            text
        )

        concepts = []

        for token in tokens:

            if token in stopwords:

                continue

            if token not in concepts:

                concepts.append(
                    token
                )

        return concepts

    def _chunk_text(
        self,
        text: str
    ):

        if not text.strip():

            return []

        chunks = []

        start = 0

        text_length = len(
            text
        )

        while start < text_length:

            end = min(
                start
                + self.chunk_size,
                text_length
            )

            if end < text_length:

                boundary = text.rfind(
                    "\n",
                    start,
                    end
                )

                if boundary <= start:

                    boundary = text.rfind(
                        " ",
                        start,
                        end
                    )

                if boundary > start:

                    end = boundary

            chunk = text[
                start:end
            ].strip()

            if chunk:

                chunks.append(
                    chunk
                )

            if end >= text_length:

                break

            start = end

        return chunks

    def _make_chunk_id(
        self,
        document_id: str,
        chunk_number: int
    ):

        return (

            f"{document_id}:"
            f"{chunk_number}"

        )

    def rebuild(self):

        library = (
            self._load_library()
        )

        new_documents = {}

        new_chunks = {}

        new_concepts = {}

        for document_id, document in (
            library.get(
                "documents",
                {}
            ).items()
        ):

            content = document.get(
                "content",
                ""
            )

            if not content:

                continue

            document_record = {

                "document_id":
                    document_id,

                "filename":
                    document.get(
                        "filename"
                    ),

                "relative_path":
                    document.get(
                        "relative_path"
                    ),

                "extension":
                    document.get(
                        "extension"
                    ),

                "content_hash":
                    document.get(
                        "content_hash"
                    ),

                "ingested_at":
                    document.get(
                        "ingested_at"
                    ),

                "indexed_at":
                    self._timestamp(),

                "status":
                    "indexed"
            }

            new_documents[
                document_id
            ] = document_record

            concepts = (
                self._extract_concepts(
                    content
                )
            )

            for concept in concepts:

                if concept not in new_concepts:

                    new_concepts[
                        concept
                    ] = {

                        "concept":
                            concept,

                        "document_count":
                            0,

                        "documents":
                            []
                    }

                new_concepts[
                    concept
                ][
                    "document_count"
                ] += 1

                new_concepts[
                    concept
                ][
                    "documents"
                ].append(
                    document_id
                )

            chunks = (
                self._chunk_text(
                    content
                )
            )

            for number, chunk in enumerate(
                chunks
            ):

                chunk_id = (
                    self._make_chunk_id(
                        document_id,
                        number
                    )
                )

                chunk_concepts = (
                    self._extract_concepts(
                        chunk
                    )
                )

                new_chunks[
                    chunk_id
                ] = {

                    "chunk_id":
                        chunk_id,

                    "document_id":
                        document_id,

                    "filename":
                        document.get(
                            "filename"
                        ),

                    "chunk_number":
                        number,

                    "content":
                        chunk,

                    "concepts":
                        chunk_concepts,

                    "source":
                        "knowledge_library"
                }

        self.index = {

            "documents":
                new_documents,

            "chunks":
                new_chunks,

            "concepts":
                new_concepts,

            "last_rebuild":
                self._timestamp(),

            "total_chunks":
                len(
                    new_chunks
                ),

            "total_concepts":
                len(
                    new_concepts
                )
        }

        self._save_index()

        return self.statistics()

    def search(
        self,
        query: str,
        limit: int = 10
    ):

        raw_query_tokens = set(
            self._tokenize(query)
        )

        query_tokens = {
            t for t in raw_query_tokens
            if t not in _QUERY_STOPWORDS
        } or raw_query_tokens

        if not query_tokens:

            return []

        chunks = list(
            self.index["chunks"].values()
        )

        total_chunks = len(chunks) or 1

        chunk_token_lists = [
            self._tokenize(chunk["content"])
            for chunk in chunks
        ]

        chunk_token_sets = [
            set(tokens) for tokens in chunk_token_lists
        ]

        doc_freq: Dict[str, int] = {}

        for tokens in chunk_token_sets:
            for token in tokens:
                doc_freq[token] = doc_freq.get(token, 0) + 1

        def idf(token: str) -> float:
            df = doc_freq.get(token, 0)
            return math.log(
                (total_chunks + 1) / (df + 1)
            ) + 1

        query_weight_total = (
            sum(idf(t) for t in query_tokens) or 1.0
        )

        results = []

        for chunk, chunk_tokens, token_list in zip(
            chunks, chunk_token_sets, chunk_token_lists
        ):

            overlap = (
                query_tokens
                & chunk_tokens
            )

            if not overlap:

                continue

            chunk_length = len(token_list) or 1

            score = 0.0

            for token in overlap:

                term_freq = token_list.count(token)

                score += (
                    idf(token)
                    * (1 + math.log(term_freq))
                )

            score = score / math.log(chunk_length + 2)

            score = score / query_weight_total

            result = dict(
                chunk
            )

            result[
                "retrieval_score"
            ] = round(
                score,
                4
            )

            result[
                "matched_concepts"
            ] = sorted(
                overlap
            )

            results.append(
                result
            )

        results.sort(

            key=lambda item:
                item.get(
                    "retrieval_score",
                    0.0
                ),

            reverse=True

        )

        return results[
            :max(
                1,
                limit
            )
        ]

    def get_concept(
        self,
        concept: str
    ):

        key = (
            concept
            .lower()
            .strip()
        )

        return (
            self.index[
                "concepts"
            ].get(
                key
            )
        )

    def get_document_chunks(
        self,
        document_id: str
    ):

        return [

            chunk

            for chunk in self.index[
                "chunks"
            ].values()

            if chunk[
                "document_id"
            ]
            == document_id

        ]

    def statistics(self):

        return {

            "indexed_documents":
                len(
                    self.index[
                        "documents"
                    ]
                ),

            "indexed_chunks":
                len(
                    self.index[
                        "chunks"
                    ]
                ),

            "indexed_concepts":
                len(
                    self.index[
                        "concepts"
                    ]
                ),

            "last_rebuild":
                self.index[
                    "last_rebuild"
                ]
        }

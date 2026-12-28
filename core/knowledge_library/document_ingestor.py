"""
Digital Todd Knowledge Library
Document Ingestion Layer v1.0

Responsibilities:

- Scan library directories
- Discover supported files
- Read documents safely
- Calculate content hashes
- Detect duplicate documents
- Extract basic metadata
- Persist ingestion records

This layer does not yet perform semantic learning.
It prepares trustworthy source material for the
autonomous evolution system.
"""

import hashlib
import json
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from core.paths import dt_path


class DocumentIngestor:

    SUPPORTED_EXTENSIONS = {
        ".txt",
        ".md",
        ".json",
        ".jsonl",
        ".csv",
        ".py",
        ".yaml",
        ".yml",
    }

    def __init__(
        self,
        incoming_path: str = dt_path("data/library/incoming"),
        processed_path: str = dt_path("data/library/processed"),
        failed_path: str = dt_path("data/library/failed"),
        index_path: str = dt_path("data/library/library_index.json"),
    ):

        self.incoming_path = Path(
            incoming_path
        )

        self.processed_path = Path(
            processed_path
        )

        self.failed_path = Path(
            failed_path
        )

        self.index_path = Path(
            index_path
        )

        self.incoming_path.mkdir(
            parents=True,
            exist_ok=True
        )

        self.processed_path.mkdir(
            parents=True,
            exist_ok=True
        )

        self.failed_path.mkdir(
            parents=True,
            exist_ok=True
        )

        self.index_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.load_errors = []
        self.write_blocked = False
        self.index = self._load_index()

    def _timestamp(self):

        return datetime.now(
            timezone.utc
        ).isoformat()

    def _default_index(self):

        return {

            "documents": {},

            "total_ingested": 0,

            "total_duplicates": 0,

            "total_failed": 0,

            "last_scan": None
        }

    def _load_index(self):
        self.load_errors = []
        self.write_blocked = False

        if not self.index_path.exists():
            return self._default_index()

        try:
            with self.index_path.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except (json.JSONDecodeError, OSError, UnicodeDecodeError) as exc:
            self.load_errors.append(str(exc))
            self.write_blocked = True
            return self._default_index()

        if not isinstance(data, dict):
            self.load_errors.append("Library index root must be a JSON object")
            self.write_blocked = True
            return self._default_index()

        documents = data.get("documents", {})
        if not isinstance(documents, dict):
            self.load_errors.append("'documents' must be a JSON object")
            self.write_blocked = True
        for key, document in (
            documents.items() if isinstance(documents, dict) else []
        ):
            if not isinstance(document, dict):
                self.load_errors.append(
                    f"Library document '{key}' must be a JSON object"
                )
                self.write_blocked = True

        for field in (
            "total_ingested", "total_duplicates", "total_failed"
        ):
            if field in data and (
                not isinstance(data[field], int)
                or isinstance(data[field], bool)
            ):
                self.load_errors.append(
                    f"Library index field '{field}' must be an integer"
                )
                self.write_blocked = True

        if self.write_blocked:
            return self._default_index()

        default = self._default_index()
        default.update(data)
        return default

    def _ensure_writable(self):
        if self.write_blocked:
            raise RuntimeError(
                "Document ingestion is blocked because the existing library "
                "index could not be loaded safely. Original data was preserved."
            )

    def _save_index(self):
        self._ensure_writable()
        temporary = self.index_path.with_suffix(
            self.index_path.suffix + ".tmp"
        )
        with temporary.open("w", encoding="utf-8") as file:
            json.dump(
                self.index,
                file,
                indent=2,
                ensure_ascii=False
            )
            file.flush()
        temporary.replace(self.index_path)


    def _hash_content(
        self,
        content: str
    ):

        return hashlib.sha256(
            content.encode(
                "utf-8"
            )
        ).hexdigest()

    def _read_file(
        self,
        path: Path
    ):

        with path.open(
            "r",
            encoding="utf-8",
            errors="replace"
        ) as file:

            return file.read()

    def _build_document_record(
        self,
        path: Path,
        content: str,
        content_hash: str
    ):

        return {

            "document_id":
                content_hash,

            "filename":
                path.name,

            "relative_path":
                str(
                    path.relative_to(
                        self.incoming_path
                    )
                ),

            "extension":
                path.suffix.lower(),

            "size_bytes":
                path.stat().st_size,

            "characters":
                len(
                    content
                ),

            "lines":
                len(
                    content.splitlines()
                ),

            "content_hash":
                content_hash,

            "ingested_at":
                self._timestamp(),

            "status":
                "ingested"
        }

    def scan(self):
        self._ensure_writable()

        self.index[
            "last_scan"
        ] = self._timestamp()

        discovered = []

        for path in self.incoming_path.rglob(
            "*"
        ):

            if not path.is_file():

                continue

            if (
                path.suffix.lower()
                not in self.SUPPORTED_EXTENSIONS
            ):

                continue

            discovered.append(
                path
            )

        self._save_index()

        return discovered

    def ingest_file(
        self,
        path: Path
    ):
        self._ensure_writable()

        try:

            content = self._read_file(
                path
            )

            content_hash = (
                self._hash_content(
                    content
                )
            )

            if content_hash in (
                self.index[
                    "documents"
                ]
            ):

                self.index[
                    "total_duplicates"
                ] += 1

                self._save_index()

                return {

                    "status":
                        "duplicate",

                    "document_id":
                        content_hash,

                    "filename":
                        path.name
                }

            record = (
                self._build_document_record(
                    path,
                    content,
                    content_hash
                )
            )

            record[
                "content"
            ] = content

            self.index[
                "documents"
            ][
                content_hash
            ] = record

            self.index[
                "total_ingested"
            ] += 1

            self._save_index()

            # This was the missing piece: processed_path was
            # created as a directory in __init__ but nothing
            # ever moved a file into it, so incoming/ grew
            # forever and every scan re-discovered the same
            # already-ingested files. Move it now that it's
            # safely recorded in the index -- content-hash
            # dedup above means even a partial/duplicate move
            # can't cause double-ingestion.
            try:

                destination = (
                    self.processed_path / path.name
                )

                if destination.exists():

                    destination = (
                        self.processed_path
                        / f"{content_hash[:8]}_{path.name}"
                    )

                shutil.move(str(path), str(destination))

            except Exception:
                # Moving the file is a bonus, not a
                # requirement -- the document is already
                # safely indexed above even if this fails
                # (e.g. permissions), so don't let a move
                # failure look like an ingestion failure.
                pass

            return {

                "status":
                    "ingested",

                "document":
                    record
            }

        except Exception as error:

            self.index[
                "total_failed"
            ] += 1

            self._save_index()

            return {

                "status":
                    "failed",

                "filename":
                    path.name,

                "error":
                    str(error)
            }

    def ingest_all(self):

        results = []

        for path in self.scan():

            result = (
                self.ingest_file(
                    path
                )
            )

            results.append(
                result
            )

        return results

    def get_document(
        self,
        document_id: str
    ):

        return (
            self.index[
                "documents"
            ].get(
                document_id
            )
        )

    def get_documents(self):

        return list(
            self.index[
                "documents"
            ].values()
        )

    def statistics(self):

        return {

            "total_ingested":
                self.index[
                    "total_ingested"
                ],

            "total_duplicates":
                self.index[
                    "total_duplicates"
                ],

            "total_failed":
                self.index[
                    "total_failed"
                ],

            "indexed_documents":
                len(
                    self.index[
                        "documents"
                    ]
                ),

            "last_scan":
                self.index[
                    "last_scan"
                ],

            "write_blocked":
                self.write_blocked,

            "load_errors":
                list(self.load_errors)
        }

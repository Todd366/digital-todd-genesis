from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from core.paths import dt_path


class DataPortal:

    ALLOWED_EXTENSIONS = {

        ".txt",
        ".md",
        ".json",
        ".py",

    }


    def __init__(

        self,

        source_root:
            str = ".",

        manifest_path:
            str =
            dt_path("data/portal/ingestion_manifest.jsonl")

    ):

        self.source_root = Path(
            source_root
        )

        self.manifest_path = Path(
            manifest_path
        )

        self.manifest_path.parent.mkdir(

            parents=True,

            exist_ok=True

        )


    def _hash_file(
        self,
        path: Path
    ):

        digest = hashlib.sha256()

        with path.open(
            "rb"
        ) as f:

            for chunk in iter(
                lambda:
                    f.read(65536),

                b""
            ):

                digest.update(
                    chunk
                )


        return digest.hexdigest()


    def scan(self):

        discovered = []


        for path in self.source_root.rglob("*"):

            if not path.is_file():

                continue


            if ".git" in path.parts:

                continue


            if path.suffix.lower() \
                not in self.ALLOWED_EXTENSIONS:

                continue


            try:

                file_hash = self._hash_file(
                    path
                )

                discovered.append({

                    "path":
                        str(path),

                    "extension":
                        path.suffix.lower(),

                    "sha256":
                        file_hash,

                    "size":
                        path.stat().st_size,

                    "modified":
                        datetime.fromtimestamp(

                            path.stat().st_mtime,

                            timezone.utc

                        ).isoformat(),

                })

            except Exception:

                continue


        return discovered


    def save_scan(
        self,
        records
    ):

        with self.manifest_path.open(

            "a",

            encoding="utf-8"

        ) as f:

            f.write(

                json.dumps(

                    {

                        "scan_time":
                            datetime.now(
                                timezone.utc
                            ).isoformat(),

                        "files":
                            records,

                    },

                    ensure_ascii=False

                )

                + "\n"

            )


        return len(records)

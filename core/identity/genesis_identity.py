from __future__ import annotations

import json
import platform
import socket
import uuid
from datetime import datetime, timezone
from pathlib import Path
from core.paths import dt_path


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class GenesisIdentity:

    def __init__(
        self,
        storage_path: str = dt_path("data/identity/genesis_identity.json")
    ):

        self.storage_path = Path(storage_path)
        self.storage_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.identity = self._load_or_create()


    def _load_or_create(self):

        if self.storage_path.exists():
            try:
                with self.storage_path.open(
                    "r",
                    encoding="utf-8"
                ) as file:
                    identity = json.load(file)
            except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
                raise RuntimeError(
                    "Existing genesis identity could not be read safely. "
                    "A replacement identity was not generated."
                ) from exc

            required = {
                "system_name", "genesis_id", "instance_id",
                "genesis_timestamp", "origin_repository",
                "canonical_identity", "current_host", "lineage_depth",
                "status",
            }
            if not isinstance(identity, dict) or not required.issubset(identity):
                raise RuntimeError(
                    "Existing genesis identity has an invalid structure. "
                    "A replacement identity was not generated."
                )

            return identity


        identity = {

            "system_name":
                "Digital Todd Genesis",

            "genesis_id":
                str(uuid.uuid4()),

            "instance_id":
                str(uuid.uuid4()),

            "genesis_timestamp":
                utc_now(),

            "parent_instance_id":
                None,

            "origin_repository":
                "digital-todd-genesis",

            "origin_principle":
                "Preserve knowledge, evidence, uncertainty, "
                "identity and cognitive continuity.",

            "current_host":
                socket.gethostname(),

            "platform":
                platform.platform(),

            "status":
                "genesis",

            "lineage_depth":
                0,

            "canonical_identity":
                "DIGITAL-TODD-GENESIS",

        }

        self._save(identity)

        return identity


    def _save(self, identity):

        temporary = self.storage_path.with_suffix(
            self.storage_path.suffix + ".tmp"
        )
        with temporary.open("w", encoding="utf-8") as file:
            json.dump(
                identity,
                file,
                indent=2,
                ensure_ascii=False
            )
            file.flush()

        temporary.replace(self.storage_path)


    def get(self, key):

        return self.identity.get(key)


    def describe(self):

        return {

            "system":
                self.identity["system_name"],

            "genesis_id":
                self.identity["genesis_id"],

            "instance_id":
                self.identity["instance_id"],

            "origin":
                self.identity["origin_repository"],

            "host":
                self.identity["current_host"],

            "lineage_depth":
                self.identity["lineage_depth"],

            "status":
                self.identity["status"],

        }

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone
from core.paths import dt_path


class GenesisBeacon:

    def __init__(
        self,
        identity_path=
        dt_path("data/identity/genesis_identity.json")
    ):

        self.identity_path = Path(
            identity_path
        )


    def fingerprint(self):

        if not self.identity_path.exists():

            return None

        data = self.identity_path.read_bytes()

        return hashlib.sha256(
            data
        ).hexdigest()


    def create(self):

        identity = {}

        if self.identity_path.exists():

            with self.identity_path.open(
                "r",
                encoding="utf-8"
            ) as f:

                identity = json.load(f)


        return {

            "canonical_identity":
                "DIGITAL-TODD-GENESIS",

            "genesis_id":
                identity.get(
                    "genesis_id"
                ),

            "instance_id":
                identity.get(
                    "instance_id"
                ),

            "parent_instance_id":
                identity.get(
                    "parent_instance_id"
                ),

            "origin_repository":
                identity.get(
                    "origin_repository"
                ),

            "lineage_depth":
                identity.get(
                    "lineage_depth",
                    0
                ),

            "identity_fingerprint":
                self.fingerprint(),

            "created_at":
                datetime.now(
                    timezone.utc
                ).isoformat()

        }

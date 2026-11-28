"""
Digital Todd Entity Registry

Maintains persistent entities known to Digital Todd.

Entity categories:

PERSON
SYSTEM
PROJECT
ORGANISATION
CONCEPT
GOAL
EVENT
PLACE
OBJECT
UNKNOWN
"""

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from core.paths import dt_path


class EntityRegistry:

    def __init__(
        self,
        path=dt_path("data/knowledge/entities.json")
    ):

        self.path = Path(path)

        self.path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.entities = self._load()

    def _timestamp(self):

        return datetime.now(
            timezone.utc
        ).isoformat()

    def _load(self):

        if not self.path.exists():

            return {}

        try:

            with self.path.open(
                "r",
                encoding="utf-8"
            ) as file:

                return json.load(file)

        except (
            json.JSONDecodeError,
            OSError
        ):

            return {}

    def _save(self):

        temporary = (
            self.path.with_suffix(
                ".tmp"
            )
        )

        with temporary.open(
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                self.entities,
                file,
                indent=2,
                ensure_ascii=False
            )

        temporary.replace(
            self.path
        )

    def normalize(
        self,
        name
    ):

        return (
            str(name)
            .strip()
            .lower()
        )

    def create_or_update(
        self,
        name,
        entity_type="UNKNOWN",
        description=None,
        confidence=0.5,
        source="internal"
    ):

        key = self.normalize(
            name
        )

        if not key:

            return None

        timestamp = (
            self._timestamp()
        )

        if key in self.entities:

            entity = (
                self.entities[key]
            )

            entity[
                "observations"
            ] += 1

            entity[
                "last_seen"
            ] = timestamp

            if description:

                entity[
                    "description"
                ] = description

            if (
                confidence
                > entity[
                    "confidence"
                ]
            ):

                entity[
                    "confidence"
                ] = confidence

        else:

            entity = {

                "id":
                    str(
                        uuid.uuid4()
                    ),

                "name":
                    name,

                "normalized_name":
                    key,

                "type":
                    entity_type.upper(),

                "description":
                    description,

                "confidence":
                    confidence,

                "source":
                    source,

                "observations":
                    1,

                "first_seen":
                    timestamp,

                "last_seen":
                    timestamp
            }

            self.entities[
                key
            ] = entity

        self._save()

        return self.entities[
            key
        ]

    def get(
        self,
        name
    ):

        return self.entities.get(
            self.normalize(
                name
            )
        )

    def exists(
        self,
        name
    ):

        return (
            self.normalize(
                name
            )
            in self.entities
        )

    def all(self):

        return list(
            self.entities.values()
        )

    def search(
        self,
        query
    ):

        query = (
            self.normalize(
                query
            )
        )

        results = []

        for entity in self.entities.values():

            name = entity[
                "normalized_name"
            ]

            description = str(
                entity.get(
                    "description",
                    ""
                )
            ).lower()

            if (
                query in name
                or query in description
            ):

                results.append(
                    entity
                )

        return results

    def statistics(self):

        types = {}

        for entity in self.entities.values():

            entity_type = entity[
                "type"
            ]

            types[
                entity_type
            ] = (
                types.get(
                    entity_type,
                    0
                )
                + 1
            )

        return {

            "total_entities":
                len(
                    self.entities
                ),

            "types":
                types
        }

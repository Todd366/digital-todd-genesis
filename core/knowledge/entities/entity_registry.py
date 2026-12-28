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
        self.load_errors = []
        self.write_blocked = False

        if not self.path.exists():
            return {}

        try:
            with self.path.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except (json.JSONDecodeError, OSError, UnicodeDecodeError) as exc:
            self.load_errors.append(str(exc))
            self.write_blocked = True
            return {}

        if not isinstance(data, dict):
            self.load_errors.append("Entity registry root must be a JSON object")
            self.write_blocked = True
            return {}

        required = {
            "id", "name", "normalized_name", "type", "confidence",
            "source", "observations", "first_seen", "last_seen",
        }
        for key, entity in data.items():
            if not isinstance(entity, dict) or not required.issubset(entity):
                self.load_errors.append(
                    f"Entity record '{key}' is missing required fields"
                )
                self.write_blocked = True
                continue
            if (
                not isinstance(entity["name"], str)
                or not isinstance(entity["normalized_name"], str)
                or not isinstance(entity["type"], str)
                or not isinstance(entity["confidence"], (int, float))
                or isinstance(entity["confidence"], bool)
                or not isinstance(entity["observations"], int)
                or isinstance(entity["observations"], bool)
            ):
                self.load_errors.append(
                    f"Entity record '{key}' contains invalid field types"
                )
                self.write_blocked = True

        if self.write_blocked:
            return {}

        return data

    def _ensure_writable(self):
        if self.write_blocked:
            raise RuntimeError(
                "Entity registry writes are blocked because the existing "
                "file could not be loaded safely. Original data was preserved."
            )

    def _save(self):
        self._ensure_writable()
        temporary = self.path.with_suffix(self.path.suffix + ".tmp")
        with temporary.open("w", encoding="utf-8") as file:
            json.dump(
                self.entities,
                file,
                indent=2,
                ensure_ascii=False
            )
            file.flush()
        temporary.replace(self.path)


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

        self._ensure_writable()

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
                types,

            "write_blocked":
                self.write_blocked,

            "load_errors":
                list(self.load_errors)
        }

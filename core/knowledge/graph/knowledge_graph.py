"""
Digital Todd Persistent Knowledge Graph

Stores relationships:

subject
    -> relation
    -> object

Example:

Todd
    --building-->
Digital Todd Genesis

Digital Todd
    --part_of-->
Digital Todd Genesis
"""

import json
from datetime import datetime, timezone
from pathlib import Path


class KnowledgeGraph:

    def __init__(
        self,
        path="data/knowledge/knowledge_graph.json"
    ):

        self.path = Path(path)

        self.path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.data = self._load()

    def _timestamp(self):

        return datetime.now(
            timezone.utc
        ).isoformat()

    def _default(self):

        return {

            "relationships": [],

            "facts": [],

            "contradictions": []
        }

    def _load(self):

        if not self.path.exists():

            return self._default()

        try:

            with self.path.open(
                "r",
                encoding="utf-8"
            ) as file:

                data = json.load(file)

            if not isinstance(
                data,
                dict
            ):

                return self._default()

            return data

        except (
            json.JSONDecodeError,
            OSError
        ):

            return self._default()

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
                self.data,
                file,
                indent=2,
                ensure_ascii=False
            )

        temporary.replace(
            self.path
        )

    def add_relationship(
        self,
        subject,
        relation,
        object_,
        confidence=0.5,
        source="internal"
    ):

        relationship = {

            "subject":
                subject,

            "relation":
                relation,

            "object":
                object_,

            "confidence":
                confidence,

            "source":
                source,

            "timestamp":
                self._timestamp()
        }

        for existing in self.data[
            "relationships"
        ]:

            if (
                existing[
                    "subject"
                ].lower()
                == subject.lower()

                and existing[
                    "relation"
                ].lower()
                == relation.lower()

                and existing[
                    "object"
                ].lower()
                == object_.lower()
            ):

                return existing

        self.data[
            "relationships"
        ].append(
            relationship
        )

        self._save()

        return relationship

    def add_fact(
        self,
        subject,
        predicate,
        value,
        confidence=0.5,
        source="internal"
    ):

        fact = {

            "subject":
                subject,

            "predicate":
                predicate,

            "value":
                value,

            "confidence":
                confidence,

            "source":
                source,

            "timestamp":
                self._timestamp()
        }

        self.data[
            "facts"
        ].append(
            fact
        )

        self._save()

        return fact

    def find_about(
        self,
        entity
    ):

        target = (
            entity.lower()
        )

        results = []

        for relationship in self.data[
            "relationships"
        ]:

            if (
                relationship[
                    "subject"
                ].lower()
                == target

                or relationship[
                    "object"
                ].lower()
                == target
            ):

                results.append(
                    relationship
                )

        for fact in self.data[
            "facts"
        ]:

            if (
                fact[
                    "subject"
                ].lower()
                == target
            ):

                results.append(
                    fact
                )

        return results

    def find_relationships(
        self,
        subject=None,
        relation=None,
        object_=None
    ):

        results = []

        for item in self.data[
            "relationships"
        ]:

            if (
                subject
                and item[
                    "subject"
                ].lower()
                != subject.lower()
            ):

                continue

            if (
                relation
                and item[
                    "relation"
                ].lower()
                != relation.lower()
            ):

                continue

            if (
                object_
                and item[
                    "object"
                ].lower()
                != object_.lower()
            ):

                continue

            results.append(
                item
            )

        return results

    def detect_contradictions(
        self
    ):

        contradictions = []

        facts = self.data[
            "facts"
        ]

        for index, first in enumerate(
            facts
        ):

            for second in facts[
                index + 1:
            ]:

                if (
                    first[
                        "subject"
                    ].lower()
                    == second[
                        "subject"
                    ].lower()

                    and first[
                        "predicate"
                    ].lower()
                    == second[
                        "predicate"
                    ].lower()

                    and first[
                        "value"
                    ].lower()
                    != second[
                        "value"
                    ].lower()
                ):

                    contradiction = {

                        "first":
                            first,

                        "second":
                            second
                    }

                    if contradiction not in (
                        contradictions
                    ):

                        contradictions.append(
                            contradiction
                        )

        self.data[
            "contradictions"
        ] = contradictions

        self._save()

        return contradictions

    def statistics(self):

        return {

            "relationships":
                len(
                    self.data[
                        "relationships"
                    ]
                ),

            "facts":
                len(
                    self.data[
                        "facts"
                    ]
                ),

            "contradictions":
                len(
                    self.data[
                        "contradictions"
                    ]
                )
        }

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
import hashlib
from pathlib import Path
from core.paths import dt_path


class KnowledgeGraph:

    def __init__(
        self,
        path=dt_path("data/knowledge/knowledge_graph.json")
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


    def _node_id(
        self,
        node_type,
        name
    ):
        """
        Generate a stable identifier for a semantic node.

        The identifier is deterministic across process restarts
        and graph reloads, while avoiding raw natural-language
        text in relationship endpoints.
        """

        identity = (
            f"{node_type}:"
            f"{name.strip().lower()}"
        )

        digest = hashlib.sha256(
            identity.encode("utf-8")
        ).hexdigest()[:24]

        return (
            f"{node_type}:"
            f"{digest}"
        )


    def _default(self):

        return {

            "relationships": [],

            "facts": [],

            "contradictions": []
        }

    def _load(self):
        """
        Load graph data without silently converting damaged files into
        writable empty graphs. A failed load blocks writes until the
        underlying file is repaired explicitly by an operator.
        """
        self.load_errors = []
        self.write_blocked = False

        if not self.path.exists():
            return self._default()

        try:
            with self.path.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except (json.JSONDecodeError, OSError) as exc:
            self.load_errors.append(str(exc))
            self.write_blocked = True
            return self._default()

        if not isinstance(data, dict):
            self.load_errors.append("Graph root must be a JSON object")
            self.write_blocked = True
            return self._default()

        required = {
            "relationships": {"subject", "relation", "object"},
            "facts": {"subject", "predicate", "value"},
        }
        for key, fields in required.items():
            records = data.get(key, [])
            if not isinstance(records, list):
                self.load_errors.append(f"'{key}' must be a list")
                self.write_blocked = True
                continue
            for index, record in enumerate(records):
                if not isinstance(record, dict) or not fields.issubset(record):
                    self.load_errors.append(
                        f"'{key}' record {index} is missing required fields"
                    )
                    self.write_blocked = True

        contradictions = data.get("contradictions", [])
        if not isinstance(contradictions, list):
            self.load_errors.append("'contradictions' must be a list")
            self.write_blocked = True

        if self.write_blocked:
            return self._default()

        # Preserve additional top-level fields for forward compatibility.
        normalized = dict(data)
        normalized.setdefault("relationships", [])
        normalized.setdefault("facts", [])
        normalized.setdefault("contradictions", [])
        return normalized

    def _ensure_writable(self):
        if getattr(self, "write_blocked", False):
            raise RuntimeError(
                "Knowledge graph writes are blocked because the existing "
                "graph file could not be loaded safely. Original data was preserved."
            )

    def _save(self):
        self._ensure_writable()
        if getattr(self, "write_blocked", False):
            raise RuntimeError(
                "Knowledge graph writes are blocked because the existing "
                "graph file could not be loaded safely. Original data was preserved."
            )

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

    def add_node(
        self,
        node_type,
        name,
        properties=None,
        confidence=0.5,
        source="internal"
    ):
        """
        Persist a semantic node and its metadata.

        Nodes are represented as facts using the reserved
        predicate ``node_type``. Additional metadata is persisted
        as separate facts using the node name as the subject.

        Identical metadata facts are deduplicated by add_fact().
        This keeps repeated research cycles idempotent while
        preserving conflicting values for contradiction detection.
        """

        properties = properties or {}

        # Persist the node type itself.
        node_fact = self.add_fact(
            subject=name,
            predicate="node_type",
            value=node_type,
            confidence=confidence,
            source=source
        )

        # Persist node metadata as semantic facts.
        for key, value in properties.items():

            self.add_fact(
                subject=name,
                predicate=str(key),
                value=value,
                confidence=confidence,
                source=source
            )

        return {
            "id": self._node_id(
                node_type,
                name
            ),
            "type": node_type,
            "name": name,
            "properties": properties,
            "confidence": confidence,
            "source": source,
            "timestamp": node_fact["timestamp"]
        }


    def add_relationship(
        self,
        subject,
        relation,
        object_,
        confidence=1.0,
        source=None
    ):
        self._ensure_writable()
        """
        Add a semantic relationship.

        Relationships are canonical:
        the same subject/relation/object triple
        is stored only once.

        Repeated observations update confidence
        and provenance instead of creating
        duplicate edges.
        """

        for existing in self.data[
            "relationships"
        ]:

            if (
                existing["subject"]
                == subject
                and existing["relation"].lower()
                == relation.lower()
                and existing["object"]
                == object_
            ):

                existing["confidence"] = max(
                    existing.get(
                        "confidence",
                        0.0
                    ),
                    confidence
                )

                if source:

                    existing["source"] = source

                existing["timestamp"] = (
                    self._timestamp()
                )

                self._save()

                return existing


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
        self._ensure_writable()

        # Identical facts are observations of the same
        # semantic assertion. Preserve the original record
        # instead of creating duplicates on every cycle.

        for existing in self.data[
            "facts"
        ]:

            if (
                existing[
                    "subject"
                ].lower()
                == subject.lower()

                and existing[
                    "predicate"
                ].lower()
                == predicate.lower()

                and str(
                    existing[
                        "value"
                    ]
                ).lower()
                == str(
                    value
                ).lower()
            ):

                return existing


        # A different value for the same subject and
        # predicate is intentionally preserved. The
        # contradiction detector can then identify it.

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
        self._ensure_writable()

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

                    and str(
                        first[
                            "value"
                        ]
                    ).lower()
                    != str(
                        second[
                            "value"
                        ]
                    ).lower()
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

    def get_node(
        self,
        node_id
    ):
        """
        Resolve a stable node ID into a semantic node.

        Node metadata is reconstructed from facts persisted with
        the node's semantic name.
        """

        if not isinstance(
            node_id,
            str
        ):

            return None

        if ":" not in node_id:

            return None

        node_type, digest = (
            node_id.split(
                ":",
                1
            )
        )

        if not node_type or not digest:

            return None

        for fact in self.data[
            "facts"
        ]:

            if (
                fact[
                    "predicate"
                ]
                != "node_type"
            ):

                continue

            name = fact[
                "subject"
            ]

            expected_id = self._node_id(
                node_type,
                name
            )

            if expected_id != node_id:

                continue

            properties = {}

            for metadata in self.data[
                "facts"
            ]:

                if (
                    metadata[
                        "subject"
                    ]
                    == name
                ):

                    predicate = metadata[
                        "predicate"
                    ]

                    if predicate == "node_type":

                        continue

                    properties[
                        predicate
                    ] = metadata[
                        "value"
                    ]

            return {
                "id":
                    node_id,

                "type":
                    node_type,

                "name":
                    name,

                "properties":
                    properties,

                "confidence":
                    fact[
                        "confidence"
                    ],

                "source":
                    fact[
                        "source"
                    ],

                "timestamp":
                    fact[
                        "timestamp"
                    ]
            }

        return None


    def find_related_context(
        self,
        node_id,
        max_depth=2,
        relation=None,
        direction="both"
    ):
        """
        Retrieve resolved semantic context surrounding a node.

        This is the graph's active-memory query layer.

        It traverses the graph from node_id and resolves each
        relationship endpoint into semantic node objects.

        Results are returned in traversal order and include:

            {
                "depth": 1,
                "subject": {...},
                "relation": "supports",
                "object": {...},
                "confidence": 0.8,
                "source": "research_cycle",
                "timestamp": "..."
            }

        The method is intentionally read-only. It does not mutate
        graph state or create new facts.
        """

        if max_depth < 1:

            return []

        paths = self.explain_path(
            node_id,
            max_depth=max_depth,
            relation=relation,
            direction=direction
        )

        context = []

        for path in paths:

            if (
                path["subject"] is None
                or path["object"] is None
            ):

                continue

            context.append(
                {
                    "depth":
                        path[
                            "depth"
                        ],

                    "subject":
                        path[
                            "subject"
                        ],

                    "relation":
                        path[
                            "relation"
                        ],

                    "object":
                        path[
                            "object"
                        ],

                    "confidence":
                        path[
                            "confidence"
                        ],

                    "source":
                        path[
                            "source"
                        ],

                    "timestamp":
                        path[
                            "timestamp"
                        ]
                }
            )

        return context


    def explain_path(
        self,
        node_id,
        max_depth=1,
        relation=None,
        direction="outgoing"
    ):
        """
        Resolve a graph traversal into human-readable semantic paths.

        Each result contains the resolved source node, relationship,
        resolved target node, and traversal depth.
        """

        traversal = self.walk(
            node_id,
            relation=relation,
            direction=direction,
            max_depth=max_depth
        )

        results = []

        for item in traversal:

            relationship = item[
                "relationship"
            ]

            subject = self.get_node(
                relationship[
                    "subject"
                ]
            )

            object_ = self.get_node(
                relationship[
                    "object"
                ]
            )

            results.append(
                {
                    "depth":
                        item[
                            "depth"
                        ],

                    "subject":
                        subject,

                    "relation":
                        relationship[
                            "relation"
                        ],

                    "object":
                        object_,

                    "confidence":
                        relationship[
                            "confidence"
                        ],

                    "source":
                        relationship[
                            "source"
                        ],

                    "timestamp":
                        relationship[
                            "timestamp"
                        ]
                }
            )

        return results


    def neighbors(
        self,
        node_id,
        relation=None,
        direction="outgoing"
    ):
        """
        Return relationship records connected to node_id.

        Relationships use stable semantic node IDs as endpoints.
        The direction can be outgoing, incoming, or both.
        """

        results = []

        for item in self.data[
            "relationships"
        ]:

            if direction == "outgoing":

                if item["subject"] != node_id:
                    continue

            elif direction == "incoming":

                if item["object"] != node_id:
                    continue

            elif direction == "both":

                if (
                    item["subject"] != node_id
                    and item["object"] != node_id
                ):
                    continue

            else:

                raise ValueError(
                    "direction must be "
                    "'outgoing', 'incoming', or 'both'"
                )

            if (
                relation
                and item["relation"].lower()
                != relation.lower()
            ):

                continue

            results.append(item)

        return results


    def walk(
        self,
        node_id,
        relation=None,
        direction="outgoing",
        max_depth=1
    ):
        """
        Traverse the semantic graph from node_id.

        Returns relationship records grouped by traversal depth.

        Each relationship is emitted at most once during a walk.
        This prevents duplicate edges when traversing with
        direction="both".
        """

        if max_depth < 1:

            return []

        if direction not in (
            "outgoing",
            "incoming",
            "both"
        ):

            raise ValueError(
                "direction must be "
                "'outgoing', 'incoming', or 'both'"
            )

        results = []

        visited_nodes = {
            node_id
        }

        visited_relationships = set()

        frontier = [
            node_id
        ]

        for depth in range(
            1,
            max_depth + 1
        ):

            next_frontier = []

            for current_id in frontier:

                relationships = self.neighbors(
                    current_id,
                    relation=relation,
                    direction=direction
                )

                for relationship in relationships:

                    relationship_key = (
                        relationship["subject"],
                        relationship["relation"],
                        relationship["object"]
                    )

                    if relationship_key in (
                        visited_relationships
                    ):

                        continue

                    visited_relationships.add(
                        relationship_key
                    )

                    if direction == "incoming":

                        next_node = (
                            relationship[
                                "subject"
                            ]
                        )

                    elif direction == "outgoing":

                        next_node = (
                            relationship[
                                "object"
                            ]
                        )

                    else:

                        if (
                            relationship[
                                "subject"
                            ]
                            == current_id
                        ):

                            next_node = (
                                relationship[
                                    "object"
                                ]
                            )

                        else:

                            next_node = (
                                relationship[
                                    "subject"
                                ]
                            )

                    results.append(
                        {
                            "depth":
                                depth,

                            "relationship":
                                relationship
                        }
                    )

                    if next_node not in (
                        visited_nodes
                    ):

                        visited_nodes.add(
                            next_node
                        )

                        next_frontier.append(
                            next_node
                        )

            frontier = next_frontier

            if not frontier:

                break

        return results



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

"""
Digital Todd Goal Memory v0.9

Maintains persistent long-term goals.

Goal lifecycle:

ACTIVE
PAUSED
COMPLETED
ABANDONED
UNKNOWN
"""

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from core.paths import dt_path


class GoalMemory:

    def __init__(
        self,
        path=dt_path("data/goals/goals.json")
    ):

        self.path = Path(
            path
        )

        self.path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.goals = self.load()

    def timestamp(self):

        return datetime.now(
            timezone.utc
        ).isoformat()

    def load(self):
        self.load_errors = []
        self.write_blocked = False

        if not self.path.exists():
            return []

        try:
            with self.path.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except (json.JSONDecodeError, OSError, UnicodeDecodeError) as exc:
            self.load_errors.append(str(exc))
            self.write_blocked = True
            return []

        if not isinstance(data, list):
            self.load_errors.append("Goal store root must be a JSON list")
            self.write_blocked = True
            return []

        required = {"id", "description", "status", "source", "confidence",
                    "observations", "created_at", "last_seen"}
        for index, goal in enumerate(data):
            if not isinstance(goal, dict) or not required.issubset(goal):
                self.load_errors.append(
                    f"Goal record {index} is missing required fields"
                )
                self.write_blocked = True
                continue

            text_fields = (
                "id", "description", "status", "source",
                "created_at", "last_seen",
            )
            if any(not isinstance(goal[field], str) for field in text_fields):
                self.load_errors.append(
                    f"Goal record {index} contains invalid text fields"
                )
                self.write_blocked = True

            if (
                not isinstance(goal["observations"], int)
                or isinstance(goal["observations"], bool)
                or not isinstance(goal["confidence"], (int, float))
                or isinstance(goal["confidence"], bool)
            ):
                self.load_errors.append(
                    f"Goal record {index} contains invalid numeric fields"
                )
                self.write_blocked = True

        if self.write_blocked:
            return []

        return data

    def _ensure_writable(self):
        if self.write_blocked:
            raise RuntimeError(
                "Goal memory writes are blocked because the existing "
                "goal file could not be loaded safely. Original data was preserved."
            )

    def save(self):
        self._ensure_writable()
        temporary = self.path.with_suffix(self.path.suffix + ".tmp")
        with temporary.open("w", encoding="utf-8") as file:
            json.dump(
                self.goals,
                file,
                indent=2,
                ensure_ascii=False
            )
            file.flush()
        temporary.replace(self.path)


    def add_goal(
        self,
        description,
        source="user_input",
        confidence=0.8
    ):
        self._ensure_writable()

        normalized = (
            description
            .lower()
            .strip()
        )

        for goal in self.goals:

            if (
                goal[
                    "description"
                ]
                .lower()
                .strip()
                == normalized
            ):

                goal[
                    "observations"
                ] += 1

                goal[
                    "last_seen"
                ] = self.timestamp()

                self.save()

                return goal

        goal = {

            "id":
                str(
                    uuid.uuid4()
                ),

            "description":
                description,

            "status":
                "ACTIVE",

            "source":
                source,

            "confidence":
                confidence,

            "observations":
                1,

            "created_at":
                self.timestamp(),

            "last_seen":
                self.timestamp()
        }

        self.goals.append(
            goal
        )

        self.save()

        return goal

    def active_goals(self):

        return [

            goal

            for goal
            in self.goals

            if goal[
                "status"
            ]
            == "ACTIVE"

        ]

    def search(
        self,
        query
    ):

        tokens = {

            token.lower()

            for token
            in query.split()

            if len(
                token
            ) > 3

        }

        results = []

        for goal in self.goals:

            description = (
                goal[
                    "description"
                ]
                .lower()
            )

            overlap = [

                token

                for token
                in tokens

                if token
                in description

            ]

            if overlap:

                result = dict(
                    goal
                )

                result[
                    "match_score"
                ] = round(

                    len(
                        overlap
                    )
                    / max(
                        len(tokens),
                        1
                    ),

                    3
                )

                results.append(
                    result
                )

        return sorted(

            results,

            key=lambda item:
                item[
                    "match_score"
                ],

            reverse=True
        )

    def update_status(
        self,
        goal_id,
        status
    ):
        self._ensure_writable()

        valid = {

            "ACTIVE",
            "PAUSED",
            "COMPLETED",
            "ABANDONED",
            "UNKNOWN"
        }

        if status not in valid:

            raise ValueError(
                f"Invalid goal status: "
                f"{status}"
            )

        for goal in self.goals:

            if (
                goal[
                    "id"
                ]
                == goal_id
            ):

                goal[
                    "status"
                ] = status

                goal[
                    "last_seen"
                ] = self.timestamp()

                self.save()

                return goal

        return None

    def statistics(self):

        return {

            "total":
                len(
                    self.goals
                ),

            "active":
                len(
                    self.active_goals()
                ),

            "completed":
                len([

                    goal

                    for goal
                    in self.goals

                    if goal[
                        "status"
                    ]
                    == "COMPLETED"

                ]),

            "abandoned":
                len([

                    goal

                    for goal
                    in self.goals

                    if goal[
                        "status"
                    ]
                    == "ABANDONED"

                ]),

            "write_blocked":
                self.write_blocked,

            "load_errors":
                list(self.load_errors)
        }

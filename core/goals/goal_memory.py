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

        if not self.path.exists():

            return []

        try:

            with self.path.open(
                "r",
                encoding="utf-8"
            ) as file:

                data = json.load(
                    file
                )

                if isinstance(
                    data,
                    list
                ):

                    return data

                return []

        except (
            json.JSONDecodeError,
            OSError
        ):

            return []

    def save(self):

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
                self.goals,
                file,
                indent=2,
                ensure_ascii=False
            )

        temporary.replace(
            self.path
        )

    def add_goal(
        self,
        description,
        source="user_input",
        confidence=0.8
    ):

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

                ])
        }

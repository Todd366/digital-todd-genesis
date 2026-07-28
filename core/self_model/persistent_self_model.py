"""
Digital Todd Persistent Self Model
"""

import json
from datetime import datetime, timezone
from pathlib import Path


class PersistentSelfModel:

    def __init__(
        self,
        path: str = "data/self/self_model.json"
    ):

        self.path = Path(path)

        self.path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.state = self._load()

    def _default(self):

        return {

            "identity":
                "Digital Todd",

            "version":
                "0.7",

            "state":
                "idle",

            "active_goal":
                None,

            "confidence":
                0.0,

            "uncertainty":
                1.0,

            "total_cycles":
                0,

            "capabilities":
                [
                    "perception",
                    "memory",
                    "reasoning",
                    "reflection",
                    "learning",
                    "self_monitoring",
                    "uncertainty_detection"
                ],

            "known_limitations":
                [
                    "no_foundation_model",
                    "limited_semantic_reasoning",
                    "limited_world_knowledge"
                ],

            "last_updated":
                None
        }

    def _load(self):

        if not self.path.exists():

            return self._default()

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

            return self._default()

    def save(self):

        self.state[
            "last_updated"
        ] = datetime.now(
            timezone.utc
        ).isoformat()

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
                self.state,
                file,
                indent=2,
                ensure_ascii=False
            )

        temporary.replace(
            self.path
        )

    def update(
        self,
        **changes
    ):

        self.state.update(
            changes
        )

        self.save()

    def increment_cycles(self):

        self.state[
            "total_cycles"
        ] += 1

        self.save()

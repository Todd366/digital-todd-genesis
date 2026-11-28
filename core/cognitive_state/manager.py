"""
Persistent cognitive state manager.
"""

import json
from pathlib import Path
from core.paths import dt_path


class CognitiveStateManager:

    def __init__(
        self,
        path: str = dt_path("data/cognition/current_state.json")
    ):

        self.path = Path(path)

        self.path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.state = self.load()

    def load(self):

        if not self.path.exists():

            return {

                "state":
                    "idle",

                "attention":
                    None,

                "active_goal":
                    None,

                "working_memory":
                    [],

                "uncertainties":
                    [],

                "hypotheses":
                    []
            }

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

            return {

                "state":
                    "idle"
            }

    def update(
        self,
        **changes
    ):

        self.state.update(
            changes
        )

        self.save()

    def save(self):

        with self.path.open(
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                self.state,
                file,
                indent=2,
                ensure_ascii=False
            )

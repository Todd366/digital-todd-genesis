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
        self.load_errors = []
        self.write_blocked = False

        default_state = {
            "state": "idle",
            "attention": None,
            "active_goal": None,
            "working_memory": [],
            "uncertainties": [],
            "hypotheses": [],
        }

        if not self.path.exists():
            return default_state

        try:
            with self.path.open("r", encoding="utf-8") as file:
                loaded = json.load(file)
        except (json.JSONDecodeError, OSError, UnicodeDecodeError) as exc:
            self.load_errors.append(str(exc))
            self.write_blocked = True
            return default_state

        if not isinstance(loaded, dict):
            self.load_errors.append("Cognitive state root must be a JSON object")
            self.write_blocked = True
            return default_state

        return loaded

    def update(
        self,
        **changes
    ):
        # Reject before changing the in-memory snapshot as well as before
        # touching disk when the source file was not safely recoverable.
        if self.write_blocked:
            self.save()

        self.state.update(changes)
        self.save()

    def save(self):
        if self.write_blocked:
            raise RuntimeError(
                "Cognitive state writes are blocked because the existing "
                "state file could not be loaded safely. Original data was preserved."
            )

        temporary = self.path.with_suffix(self.path.suffix + ".tmp")
        with temporary.open("w", encoding="utf-8") as file:
            json.dump(self.state, file, indent=2, ensure_ascii=False)
            file.flush()

        temporary.replace(self.path)

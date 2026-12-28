"""
Digital Todd Persistent Self Model
"""

import json
from datetime import datetime, timezone
from pathlib import Path
from core.paths import dt_path


class PersistentSelfModel:

    def __init__(
        self,
        path: str = dt_path("data/self/self_model.json")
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
        self.load_errors = []
        self.write_blocked = False

        if not self.path.exists():
            return self._default()

        try:
            with self.path.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except (json.JSONDecodeError, OSError, UnicodeDecodeError) as exc:
            self.load_errors.append(str(exc))
            self.write_blocked = True
            return self._default()

        if not isinstance(data, dict):
            self.load_errors.append("Self-model root must be a JSON object")
            self.write_blocked = True
            return self._default()

        default = self._default()
        expected_types = {
            "identity": str,
            "version": str,
            "state": str,
            "confidence": (int, float),
            "uncertainty": (int, float),
            "total_cycles": int,
            "capabilities": list,
            "known_limitations": list,
        }
        for key, expected in expected_types.items():
            if key in data and (
                not isinstance(data[key], expected)
                or (key == "total_cycles" and isinstance(data[key], bool))
            ):
                self.load_errors.append(
                    f"Self-model field '{key}' has an invalid type"
                )
                self.write_blocked = True

        if self.write_blocked:
            return default

        default.update(data)
        return default

    def _ensure_writable(self):
        if self.write_blocked:
            raise RuntimeError(
                "Self-model writes are blocked because the existing "
                "state file could not be loaded safely. Original data was preserved."
            )

    def save(self):
        self._ensure_writable()
        self.state["last_updated"] = datetime.now(
            timezone.utc
        ).isoformat()

        temporary = self.path.with_suffix(self.path.suffix + ".tmp")
        with temporary.open("w", encoding="utf-8") as file:
            json.dump(
                self.state,
                file,
                indent=2,
                ensure_ascii=False
            )
            file.flush()

        temporary.replace(self.path)
        self._sync_to_neon()
        self._sync_genesis_state()

    def _sync_genesis_state(self):
        """
        Connects genesis_state (formal genesis_id/instance_id
        identity lineage with fingerprint-verified persistence)
        into the same save cycle.
        """

        try:

            from core.genesis_state.bridge import (
                sync_genesis_state
            )

            sync_genesis_state(
                active_capabilities=self.state.get(
                    "capabilities", []
                ),
                known_facts=[],
                uncertainties=self.state.get(
                    "known_limitations", []
                ),
                epistemic_state={
                    "confidence": self.state.get(
                        "confidence"
                    ),
                    "uncertainty": self.state.get(
                        "uncertainty"
                    ),
                },
            )

        except Exception:
            pass

    def _sync_to_neon(self):
        """
        Best-effort durable backup of the local self-model to
        Neon -- local JSON stays primary, this is purely additive
        and must never break a save() call.
        """

        try:

            from core.persistence.neon_store import (
                sync_self_model
            )

            sync_self_model(
                version=self.state.get("version", ""),
                total_cycles=self.state.get(
                    "total_cycles", 0
                ),
                confidence=self.state.get("confidence"),
                uncertainty=self.state.get("uncertainty"),
                active_goal=self.state.get("active_goal"),
                capabilities=self.state.get(
                    "capabilities", []
                ),
                known_limitations=self.state.get(
                    "known_limitations", []
                ),
                self_corrections=self.state.get(
                    "self_corrections", 0
                ),
            )

        except Exception:
            pass

    def update(
        self,
        **changes
    ):
        self._ensure_writable()
        self.state.update(changes)
        self.save()

    def increment_cycles(self):
        self._ensure_writable()
        self.state["total_cycles"] += 1
        self.save()

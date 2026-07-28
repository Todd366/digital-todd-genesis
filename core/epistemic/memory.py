from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any
import json
import tempfile


@dataclass
class PersistentEpistemicMemory:
    """
    Persistent storage for Digital Todd epistemic state.

    R17.1 deliberately uses a transparent JSON representation.

    The purpose is not database scalability yet.

    The purpose is to prove:

        epistemic state
            ->
        persistent storage
            ->
        process termination
            ->
        reload
            ->
        recovered epistemic state

    The stored representation is intentionally explicit
    and human-readable.
    """

    path: Path

    def __post_init__(self) -> None:
        self.path = Path(self.path)

    def save(
        self,
        state: dict[str, Any],
    ) -> None:
        """
        Persist epistemic state atomically.

        A temporary file is written first and then
        replaced into the final location.

        This prevents partially-written JSON from
        becoming the active state file.
        """

        self.path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        payload = json.dumps(
            state,
            indent=2,
            sort_keys=True,
        )

        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=self.path.parent,
            delete=False,
        ) as temporary:

            temporary.write(payload)
            temporary_path = Path(
                temporary.name
            )

        temporary_path.replace(
            self.path
        )

    def load(self) -> dict[str, Any]:
        """
        Load previously persisted epistemic state.
        """

        if not self.path.exists():
            raise FileNotFoundError(
                f"Persistent epistemic state not found: "
                f"{self.path}"
            )

        with self.path.open(
            "r",
            encoding="utf-8",
        ) as file:

            state = json.load(file)

        if not isinstance(
            state,
            dict,
        ):
            raise ValueError(
                "Persistent epistemic state "
                "must be a JSON object."
            )

        return state

    def exists(self) -> bool:
        return self.path.exists()

    def delete(self) -> None:
        """
        Delete persisted state.

        Primarily used by controlled tests.
        """

        if self.path.exists():
            self.path.unlink()

    def to_dict(self) -> dict[str, Any]:
        return {
            "path": str(self.path),
            "exists": self.exists(),
        }

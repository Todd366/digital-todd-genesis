from __future__ import annotations

from pathlib import Path
from typing import Any
import json
import tempfile

from .genesis_state import GenesisState


class GenesisStatePersistence:
    """
    Atomic persistence for integrated Genesis State.

    This layer deliberately remains transparent JSON in R19.

    The goal is continuity verification, not database scalability.
    """

    def __init__(
        self,
        path: str | Path,
    ) -> None:

        self.path = Path(path)


    def save(
        self,
        state: GenesisState,
    ) -> None:

        self.path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        payload: dict[str, Any] = (
            state.to_dict()
        )

        payload[
            "state_fingerprint"
        ] = state.fingerprint()

        serialized = json.dumps(
            payload,
            indent=2,
            sort_keys=True,
            ensure_ascii=False,
        )

        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=self.path.parent,
            delete=False,
        ) as temporary:

            temporary.write(
                serialized
            )

            temporary_path = Path(
                temporary.name
            )

        temporary_path.replace(
            self.path
        )


    def load(
        self,
    ) -> GenesisState:

        if not self.path.exists():

            raise FileNotFoundError(
                f"Genesis State not found: "
                f"{self.path}"
            )

        with self.path.open(
            "r",
            encoding="utf-8",
        ) as file:

            payload = json.load(
                file
            )

        if not isinstance(
            payload,
            dict,
        ):

            raise ValueError(
                "Genesis State must be "
                "a JSON object."
            )

        stored_fingerprint = payload.pop(
            "state_fingerprint",
            None,
        )

        state = GenesisState.from_dict(
            payload
        )

        calculated_fingerprint = (
            state.fingerprint()
        )

        if (
            stored_fingerprint is not None
            and stored_fingerprint
            != calculated_fingerprint
        ):

            raise ValueError(
                "Genesis State integrity failure: "
                "stored fingerprint does not match "
                "reconstructed state."
            )

        return state


    def exists(
        self,
    ) -> bool:

        return self.path.exists()

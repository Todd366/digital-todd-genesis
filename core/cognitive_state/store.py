from __future__ import annotations

import json

from pathlib import Path

from typing import List, Optional

from .state import CognitiveState
from core.paths import dt_path


class CognitiveStateStore:


    def __init__(
        self,
        storage_path: str =
        dt_path("data/cognitive_state/states.jsonl")
    ):

        self.storage_path = Path(
            storage_path
        )

        self.storage_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )


    def save(
        self,
        state: CognitiveState
    ):

        with self.storage_path.open(
            "a",
            encoding="utf-8"
        ) as f:

            f.write(
                json.dumps(
                    state.to_dict(),
                    ensure_ascii=False
                )
                + "\n"
            )

        return state


    def all_states(
        self
    ) -> List[CognitiveState]:

        if not self.storage_path.exists():

            return []

        results = []

        with self.storage_path.open(
            "r",
            encoding="utf-8"
        ) as f:

            for line in f:

                line = line.strip()

                if not line:

                    continue

                data = json.loads(
                    line
                )

                results.append(
                    CognitiveState(
                        **data
                    )
                )

        return results


    def latest_for(
        self,
        subject: str
    ) -> Optional[CognitiveState]:

        states = [
            s
            for s in self.all_states()
            if s.subject == subject
        ]

        if not states:

            return None

        return states[-1]

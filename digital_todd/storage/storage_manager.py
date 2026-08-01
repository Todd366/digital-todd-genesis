from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any, Dict, List, Optional


class StorageManager:
    """
    Durable local storage for Digital Todd.

    Designed to work from the project directory now and later
    relocate cleanly to an SD card or another storage device.

    Storage is JSON-based for transparency and portability.
    """

    def __init__(
        self,
        root: str = "digital_todd/storage/data",
    ):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

        self._lock = threading.RLock()

    def _path(self, name: str) -> Path:
        if not name.endswith(".json"):
            name = f"{name}.json"

        return self.root / name

    def save(
        self,
        name: str,
        data: Any,
    ) -> None:
        path = self._path(name)

        with self._lock:
            temporary = path.with_suffix(".tmp")

            with temporary.open(
                "w",
                encoding="utf-8",
            ) as handle:
                json.dump(
                    data,
                    handle,
                    indent=2,
                    ensure_ascii=False,
                    default=str,
                )

            temporary.replace(path)

    def load(
        self,
        name: str,
        default: Any = None,
    ) -> Any:

        path = self._path(name)

        with self._lock:
            if not path.exists():
                return default

            try:
                with path.open(
                    "r",
                    encoding="utf-8",
                ) as handle:
                    return json.load(handle)

            except (
                json.JSONDecodeError,
                OSError,
            ):
                return default

    def append(
        self,
        name: str,
        item: Any,
    ) -> List[Any]:

        current = self.load(
            name,
            default=[],
        )

        if not isinstance(current, list):
            current = []

        current.append(item)

        self.save(
            name,
            current,
        )

        return current

    def exists(
        self,
        name: str,
    ) -> bool:
        return self._path(name).exists()

    def delete(
        self,
        name: str,
    ) -> bool:

        path = self._path(name)

        with self._lock:
            if not path.exists():
                return False

            path.unlink()
            return True

    def list_files(self) -> List[str]:
        return sorted(
            path.name
            for path in self.root.glob("*.json")
        )

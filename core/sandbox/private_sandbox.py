"""A bounded, non-executing thought sandbox with no access to live memory."""

import json
import os
import shutil
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path

from core.paths import dt_path


DEFAULT_CAPACITY = 1024 * 1024 * 1024


class PrivateSandbox:
    def __init__(self, root=None, capacity_bytes=DEFAULT_CAPACITY):
        self.root = Path(root or dt_path("data/sandbox"))
        self.capacity_bytes = int(capacity_bytes)
        self.root.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat()

    def usage_bytes(self):
        total = 0
        for path in self.root.rglob("*"):
            if path.is_file():
                try:
                    total += path.stat().st_size
                except OSError:
                    continue
        return total

    def write_thought(self, name, content):
        name = str(name or "").strip()
        if not name or "/" in name or "\\" in name or name in (".", ".."):
            raise ValueError("Sandbox thought names must be plain file names.")
        if not name.endswith(".txt"):
            name += ".txt"
        content = str(content or "")
        size = len(content.encode("utf-8"))
        if self.usage_bytes() + size > self.capacity_bytes:
            raise RuntimeError("Sandbox capacity exceeded; the write was refused.")
        path = self.root / name
        fd, temp_path = tempfile.mkstemp(
            dir=str(self.root), prefix=".thought-", text=True
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(content)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(temp_path, path)
        except Exception:
            try:
                os.unlink(temp_path)
            except OSError:
                pass
            raise
        record = {
            "thought_id": str(uuid.uuid4()),
            "name": name,
            "label": "own_thought_unverified",
            "timestamp": self._now(),
            "bytes": size,
        }
        manifest = self.root / "thought_manifest.jsonl"
        with manifest.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")
        return record

    def read_thought(self, name):
        name = str(name or "").strip()
        if not name or "/" in name or "\\" in name:
            raise ValueError("Sandbox thought names must be plain file names.")
        if not name.endswith(".txt"):
            name += ".txt"
        path = self.root / name
        if not path.is_file():
            return None
        try:
            return path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise RuntimeError("Sandbox thought could not be read safely.") from exc

    def list_thoughts(self):
        return sorted(
            path.name for path in self.root.glob("*.txt")
            if path.is_file()
        )

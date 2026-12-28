import json
import os
import tempfile
from pathlib import Path
from datetime import datetime, timezone


class KnowledgeEngine:

    def __init__(
        self,
        path="core/knowledge/todd_knowledge.json"
    ):
        self.path = Path(path)
        self.load_errors = []
        self.write_blocked = False

        if not self.path.exists():
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text("[]", encoding="utf-8")

    def load(self):
        """Read knowledge without converting damaged data into a writable empty store."""
        self.load_errors = []
        self.write_blocked = False

        if not self.path.exists():
            return []

        try:
            knowledge = json.loads(
                self.path.read_text(encoding="utf-8")
            )
        except (json.JSONDecodeError, OSError, UnicodeDecodeError) as exc:
            self.load_errors.append(str(exc))
            self.write_blocked = True
            return []

        if not isinstance(knowledge, list):
            self.load_errors.append("Knowledge store root must be a JSON list")
            self.write_blocked = True
            return []

        for index, item in enumerate(knowledge):
            if not isinstance(item, dict):
                self.load_errors.append(
                    f"Knowledge record {index} must be a JSON object"
                )
                self.write_blocked = True

        if self.write_blocked:
            return []

        return knowledge

    def _save(self, knowledge):
        if self.write_blocked:
            raise RuntimeError(
                "Knowledge writes are blocked because the existing "
                "knowledge file could not be loaded safely. Original data was preserved."
            )

        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=str(self.path.parent),
                prefix=f".{self.path.name}.",
                suffix=".tmp",
                delete=False,
            ) as temporary:
                temporary_path = Path(temporary.name)
                json.dump(
                    knowledge,
                    temporary,
                    indent=2,
                    ensure_ascii=False,
                )
                temporary.flush()
                os.fsync(temporary.fileno())

            temporary_path.replace(self.path)
            temporary_path = None
        finally:
            if temporary_path is not None:
                try:
                    temporary_path.unlink()
                except FileNotFoundError:
                    pass

    def assimilate(self, observation):
        knowledge = self.load()

        if self.write_blocked:
            raise RuntimeError(
                "Knowledge writes are blocked because the existing "
                "knowledge file could not be loaded safely. Original data was preserved."
            )

        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "observation": observation,
            "confidence": 50,
            "status": "learned",
        }

        knowledge.append(entry)
        self._save(knowledge)
        return entry

    def search(self, term):
        knowledge = self.load()
        return [
            item for item in knowledge
            if term.lower() in str(item).lower()
        ]

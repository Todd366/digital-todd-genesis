"""
core/conversation/preferences.py -- conversation preferences Todd can set by talking.

Persisted as JSON (data/preferences/conversation_prefs.json) when persist=True (Todd);
session-only when persist=False (any other speaker). Only keys declared in DEFAULTS exist.
"""
import json
import os

from core.paths import dt_path

DEFAULTS = {"show_sources": True}


class ConversationPrefs:
    def __init__(self, path=None, persist=True):
        self.path = path or dt_path("data/preferences/conversation_prefs.json")
        self.persist = persist
        self.values = dict(DEFAULTS)
        self.load_errors = []
        self.write_errors = []
        self.write_blocked = False
        if persist:
            self._load()

    def _load(self):
        self.load_errors = []
        self.write_blocked = False
        try:
            with open(self.path, encoding="utf-8") as file:
                data = json.load(file)
        except FileNotFoundError:
            return
        except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
            self.load_errors.append(str(exc))
            self.write_blocked = True
            return

        if not isinstance(data, dict):
            self.load_errors.append(
                "Conversation preferences root must be a JSON object"
            )
            self.write_blocked = True
            return

        for key in DEFAULTS:
            if key in data:
                if isinstance(data[key], type(DEFAULTS[key])):
                    self.values[key] = data[key]
                else:
                    self.load_errors.append(
                        f"Preference '{key}' has an invalid type"
                    )
                    self.write_blocked = True

    def _save(self):
        if self.write_blocked:
            raise RuntimeError(
                "Preference writes are blocked because the existing "
                "file could not be loaded safely. Original data was preserved."
            )

        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        temporary = self.path + ".tmp"
        with open(temporary, "w", encoding="utf-8") as file:
            json.dump(self.values, file, indent=2, sort_keys=True)
            file.flush()
        os.replace(temporary, self.path)

    def get(self, key, default=None):
        return self.values.get(key, default)

    def set(self, key, value):
        if key not in DEFAULTS:
            raise KeyError("unknown preference: %s" % key)
        if self.persist and self.write_blocked:
            raise RuntimeError(
                "Preference writes are blocked because the existing "
                "file could not be loaded safely. Original data was preserved."
            )

        previous = self.values.get(key)
        self.values[key] = value
        if self.persist:
            try:
                self._save()
            except OSError as exc:
                self.write_errors.append(str(exc))
                self.values[key] = previous

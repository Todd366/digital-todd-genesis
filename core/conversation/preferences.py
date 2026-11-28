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
        if persist:
            self._load()

    def _load(self):
        try:
            with open(self.path, encoding="utf-8") as fh:
                data = json.load(fh)
            for k in DEFAULTS:
                if k in data and isinstance(data[k], type(DEFAULTS[k])):
                    self.values[k] = data[k]
        except Exception:
            pass

    def get(self, key, default=None):
        return self.values.get(key, default)

    def set(self, key, value):
        if key not in DEFAULTS:
            raise KeyError("unknown preference: %s" % key)
        self.values[key] = value
        if self.persist:
            try:
                os.makedirs(os.path.dirname(self.path), exist_ok=True)
                tmp = self.path + ".tmp"
                with open(tmp, "w", encoding="utf-8") as fh:
                    json.dump(self.values, fh, indent=2, sort_keys=True)
                os.replace(tmp, self.path)
            except Exception:
                pass

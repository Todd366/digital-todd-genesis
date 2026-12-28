"""
core/identity/identity_loader.py

Reads Digital Todd's real identity and self-model data from disk and
returns a compact dict suitable for injecting into the model prompt.

This is additive only. It does not modify genesis_identity.json,
self_model.json, or anything else. It reads them.

If either file is missing or malformed, it falls back to a minimal
static identity so the conversation engine never crashes on this.
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict

_BASE_DIR = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)

GENESIS_IDENTITY_PATH = os.path.join(
    _BASE_DIR, "data", "identity", "genesis_identity.json"
)

SELF_MODEL_PATH = os.path.join(
    _BASE_DIR, "data", "self", "self_model.json"
)

_FALLBACK_IDENTITY = {
    "name": "Digital Todd Genesis",
    "canonical_identity": "DIGITAL-TODD-GENESIS",
    "version": "unknown",
    "total_cycles": 0,
    "capabilities": [],
    "known_limitations": [],
    "confidence": None,
    "uncertainty": None,
}


def _safe_load_json(path: str) -> Dict[str, Any]:
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return {}

    return data if isinstance(data, dict) else {}


def load_identity_snapshot() -> Dict[str, Any]:
    """
    Returns a compact identity/self-model snapshot for prompt injection.
    Safe to call every turn -- cheap file reads, no caching assumptions
    baked in, so it stays current if self_model.json changes mid-session.
    """

    genesis = _safe_load_json(GENESIS_IDENTITY_PATH)
    self_model = _safe_load_json(SELF_MODEL_PATH)

    if not genesis and not self_model:
        return dict(_FALLBACK_IDENTITY)

    return {
        "name": genesis.get("system_name", _FALLBACK_IDENTITY["name"]),
        "canonical_identity": genesis.get(
            "canonical_identity", _FALLBACK_IDENTITY["canonical_identity"]
        ),
        "genesis_id": genesis.get("genesis_id"),
        "instance_id": genesis.get("instance_id"),
        "genesis_timestamp": genesis.get("genesis_timestamp"),
        "version": self_model.get("version", _FALLBACK_IDENTITY["version"]),
        "total_cycles": self_model.get(
            "total_cycles", _FALLBACK_IDENTITY["total_cycles"]
        ),
        "capabilities": self_model.get(
            "capabilities", _FALLBACK_IDENTITY["capabilities"]
        ),
        "known_limitations": self_model.get(
            "known_limitations", _FALLBACK_IDENTITY["known_limitations"]
        ),
        "confidence": self_model.get("confidence"),
        "uncertainty": self_model.get("uncertainty"),
    }


def identity_as_prompt_line() -> str:
    """
    One-line, human-readable identity summary for inclusion directly
    in the system/model prompt text (not just the cognitive_packet dict).
    """

    snap = load_identity_snapshot()

    caps = ", ".join(snap.get("capabilities") or []) or "general reasoning"
    limits = ", ".join(snap.get("known_limitations") or []) or "none recorded"

    return (
        f"You are {snap.get('name')} ({snap.get('canonical_identity')}), "
        f"version {snap.get('version')}, on cycle {snap.get('total_cycles')}. "
        f"Capabilities: {caps}. Known limitations: {limits}. "
        f"Speak naturally and conversationally as yourself -- not as a "
        f"generic assistant."
    )

"""
core/genesis_state/bridge.py

Wires the genesis_state module (GenesisState, GenesisStatePersistence
-- both fully built, both 100% disconnected before this) into the
live cognitive cycle.

Purpose: give Digital Todd a formal, tamper-evident identity record
that's meant to survive a hardware move -- the genesis_id is created
once and never changes; the instance_id identifies THIS particular
install (this phone). When the roadmap's next step happens (phone ->
computer), the genesis_id carries over and proves it's a continuation,
not a fresh copy starting from nothing.

Deliberately minimal for this first wiring pass: snapshots known
facts, active capabilities, and uncertainties from the existing
self-model state on every save. State transition logging (explicit
before/after records with a stated cause) is real, working code in
transition.py but isn't wired in yet -- it needs a clear trigger
for what counts as a meaningful transition, which deserves its own
design pass rather than being bolted on here.
"""

from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Optional

from core.genesis_state.genesis_state import GenesisState
from core.genesis_state.persistence import GenesisStatePersistence
from core.paths import dt_path

_GENESIS_ID_PATH = Path(dt_path("data/genesis_state/genesis_id.txt"))
_INSTANCE_ID_PATH = Path(dt_path("data/genesis_state/instance_id.txt"))
_STATE_PATH = Path(dt_path("data/genesis_state/current_state.json"))

_LEGACY_IDENTITY_PATH = Path(
    dt_path("data/identity/genesis_identity.json")
)


def _read_legacy_identity():
    """
    An older genesis-identity record predates this module by
    weeks (data/identity/genesis_identity.json, used by
    core/lineage/genesis_beacon.py in research_mode). This
    module originally generated a brand-new random genesis_id
    without checking for that existing record first. The legacy
    file's genesis_id is the true original and takes priority.
    """

    if not _LEGACY_IDENTITY_PATH.exists():
        return None

    try:
        with _LEGACY_IDENTITY_PATH.open(
            "r", encoding="utf-8"
        ) as file:
            identity = json.load(file)
    except (OSError, json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise RuntimeError(
            "Legacy genesis identity exists but cannot be read safely. "
            "A new genesis ID will not be generated."
        ) from exc

    if (
        not isinstance(identity, dict)
        or not isinstance(identity.get("genesis_id"), str)
        or not identity["genesis_id"].strip()
    ):
        raise RuntimeError(
            "Legacy genesis identity is missing a valid genesis_id. "
            "A new genesis ID will not be generated."
        )

    return identity


def _read_or_create(path: Path) -> str:
    """
    The genesis_id and instance_id are each created exactly once
    and then reused forever after -- that permanence is the whole
    point (genesis_id proves "same Digital Todd", instance_id
    proves "this specific install").
    """

    if path.exists():
        existing = path.read_text(encoding="utf-8").strip()
        if not existing:
            raise RuntimeError(
                f"Existing identity ID file is empty: {path}. "
                "A replacement ID was not generated."
            )
        return existing

    path.parent.mkdir(parents=True, exist_ok=True)
    new_id = str(uuid.uuid4())
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(new_id, encoding="utf-8")
    temporary.replace(path)
    return new_id


def get_genesis_id() -> str:

    legacy = _read_legacy_identity()
    legacy_id = legacy.get("genesis_id") if legacy else None

    if not _GENESIS_ID_PATH.exists():

        if legacy_id:

            _GENESIS_ID_PATH.parent.mkdir(
                parents=True, exist_ok=True
            )

            _GENESIS_ID_PATH.write_text(
                legacy_id, encoding="utf-8"
            )

            return legacy_id

        return _read_or_create(_GENESIS_ID_PATH)

    try:
        current = _GENESIS_ID_PATH.read_text(
            encoding="utf-8"
        ).strip()
    except (OSError, UnicodeDecodeError) as exc:
        if not legacy_id:
            raise RuntimeError(
                "Existing genesis ID is unreadable and no valid legacy ID exists. "
                "A replacement ID was not generated."
            ) from exc
        current = None

    if not current and not legacy_id:
        raise RuntimeError(
            "Existing genesis ID file is empty and no valid legacy ID exists. "
            "A replacement ID was not generated."
        )

    if legacy_id and current != legacy_id:
        temporary = _GENESIS_ID_PATH.with_suffix(
            _GENESIS_ID_PATH.suffix + ".tmp"
        )
        temporary.write_text(legacy_id, encoding="utf-8")
        temporary.replace(_GENESIS_ID_PATH)
        return legacy_id

    return current


def get_instance_id() -> str:
    return _read_or_create(_INSTANCE_ID_PATH)


def sync_genesis_state(
    active_capabilities: Optional[list] = None,
    known_facts: Optional[list] = None,
    uncertainties: Optional[list] = None,
    epistemic_state: Optional[dict] = None,
) -> bool:
    """
    Loads the existing genesis state if present (preserving
    state_id lineage via previous_state_id), updates it with the
    latest snapshot, and saves with fingerprint verification.
    Fails soft -- this must never be able to break a save() call
    the way the local self-model JSON write already doesn't.
    """

    try:

        persistence = GenesisStatePersistence(_STATE_PATH)

        genesis_id = get_genesis_id()
        instance_id = get_instance_id()

        previous_state_id = None

        if persistence.exists():

            try:
                previous = persistence.load()
                previous_state_id = previous.state_id

            except ValueError:
                # Fingerprint mismatch -- the file was corrupted
                # or tampered with. Don't silently trust it as a
                # lineage parent; start a fresh state_id instead
                # so the break is visible in the lineage itself
                # rather than papered over.
                previous_state_id = None

        state = GenesisState(
            genesis_id=genesis_id,
            instance_id=instance_id,
            previous_state_id=previous_state_id,
        )

        for capability in (active_capabilities or []):
            state.add_capability(capability)

        for fact in (known_facts or []):
            state.add_known_fact(fact)

        for uncertainty in (uncertainties or []):
            state.add_uncertainty(uncertainty)

        if epistemic_state:
            state.set_epistemic_state(epistemic_state)

        persistence.save(state)

        return True

    except Exception:
        return False


def verify_integrity() -> dict:
    """
    Diagnostic helper -- confirms the current genesis state file
    hasn't been corrupted or tampered with since it was last saved.
    Returns a dict rather than raising, so a status command can
    show this to Todd directly.
    """

    try:

        persistence = GenesisStatePersistence(_STATE_PATH)

        if not persistence.exists():
            return {
                "exists": False,
                "verified": None,
            }

        state = persistence.load()

        return {
            "exists": True,
            "verified": True,
            "genesis_id": state.genesis_id,
            "instance_id": state.instance_id,
            "state_id": state.state_id,
        }

    except ValueError as e:

        return {
            "exists": True,
            "verified": False,
            "error": str(e),
        }

    except Exception as e:

        return {
            "exists": None,
            "verified": None,
            "error": str(e),
        }

"""
core/persistence/neon_store.py

Durable off-device backup for Digital Todd's memory. Local JSON
files under data/ stay the primary, always-available store --
nothing about the live conversation loop should ever block on
network access. This module is a best-effort SYNC layer on top of
that, not a replacement for it: if Neon is unreachable (no signal,
DNS hiccup, whatever), every function here fails soft and returns
None/False rather than raising into the conversation path.

Why this exists: a Termux kill (OS memory pressure, backgrounding)
can lose in-memory state before it's flushed to the local JSON
files. This gives that state a second, durable home that survives
the phone itself being wiped or replaced.

Connection comes from the DIGITAL_TODD_DB_URL environment variable
-- never hardcoded, never committed. If it's unset, every function
here is a safe no-op.
"""

from __future__ import annotations

import os
from typing import Any, Optional

try:
    import psycopg2
    import psycopg2.extras
    _PSYCOPG2_AVAILABLE = True
except ImportError:
    _PSYCOPG2_AVAILABLE = False


def _get_connection():
    """
    Returns a live connection, or None if unavailable for any
    reason (env var unset, psycopg2 missing, network down, bad
    credentials). Callers should always handle a None return --
    this is intentionally silent about *why* it failed at this
    layer; see the public functions below for logging.
    """

    if not _PSYCOPG2_AVAILABLE:
        return None

    db_url = os.environ.get("DIGITAL_TODD_DB_URL")

    if not db_url:
        return None

    try:
        return psycopg2.connect(db_url, connect_timeout=5)
    except Exception:
        return None


def is_available() -> bool:
    """
    Cheap reachability check for callers (e.g. a status command)
    that want to tell the user whether Neon sync is currently
    working, without it being a silent, invisible failure mode.
    """

    conn = _get_connection()

    if conn is None:
        return False

    conn.close()
    return True


def sync_self_model(
    version: str,
    total_cycles: int,
    confidence: Optional[float] = None,
    uncertainty: Optional[float] = None,
    active_goal: Optional[str] = None,
    capabilities: Optional[list] = None,
    known_limitations: Optional[list] = None,
    self_corrections: int = 0,
    speaker_id: str = "todd",
) -> bool:
    """
    Appends a new self-model snapshot row (not an update-in-place)
    -- matches the existing local philosophy in
    persistent_self_model.py of recording corrections rather than
    erasing history. Returns True on success, False on any
    failure (including simply being offline).
    """

    conn = _get_connection()

    if conn is None:
        return False

    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO digital_todd_self_model
                        (speaker_id, version, total_cycles,
                         confidence, uncertainty, active_goal,
                         capabilities, known_limitations,
                         self_corrections)
                    VALUES
                        (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        speaker_id,
                        version,
                        total_cycles,
                        confidence,
                        uncertainty,
                        active_goal,
                        psycopg2.extras.Json(capabilities or []),
                        psycopg2.extras.Json(
                            known_limitations or []
                        ),
                        self_corrections,
                    ),
                )
        return True

    except Exception:
        return False

    finally:
        conn.close()


def log_episodic_memory(
    content: str,
    source: Optional[str] = None,
    confidence: Optional[float] = None,
    speaker_id: str = "todd",
) -> bool:

    conn = _get_connection()

    if conn is None:
        return False

    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO digital_todd_episodic_memory
                        (speaker_id, content, source, confidence)
                    VALUES
                        (%s, %s, %s, %s)
                    """,
                    (speaker_id, content, source, confidence),
                )
        return True

    except Exception:
        return False

    finally:
        conn.close()


def log_cognitive_event(
    event_type: str,
    payload: Optional[dict] = None,
    speaker_id: str = "todd",
) -> bool:

    conn = _get_connection()

    if conn is None:
        return False

    try:
        with conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO digital_todd_cognitive_ledger
                        (speaker_id, event_type, payload)
                    VALUES
                        (%s, %s, %s)
                    """,
                    (
                        speaker_id,
                        event_type,
                        psycopg2.extras.Json(payload or {}),
                    ),
                )
        return True

    except Exception:
        return False

    finally:
        conn.close()


def fetch_latest_self_model(
    speaker_id: str = "todd",
) -> Optional[dict]:
    """
    Recovery path: pulls the most recent self-model snapshot back
    from Neon. Meant for the case where local JSON was lost (e.g.
    the phone itself changed) but Neon sync had been running.
    """

    conn = _get_connection()

    if conn is None:
        return None

    try:
        with conn:
            with conn.cursor(
                cursor_factory=psycopg2.extras.RealDictCursor
            ) as cur:
                cur.execute(
                    """
                    SELECT *
                    FROM digital_todd_self_model
                    WHERE speaker_id = %s
                    ORDER BY updated_at DESC
                    LIMIT 1
                    """,
                    (speaker_id,),
                )
                row = cur.fetchone()
                return dict(row) if row else None

    except Exception:
        return None

    finally:
        conn.close()

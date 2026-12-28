"""
core/identity/speaker_auth.py

Real speaker verification: decides whether the person at the keyboard
is Todd (passphrase-verified) or someone else (Guest).

- Passphrase is stored ONLY as a salted KDF hash (scrypt, falling back
  to PBKDF2-SHA256) in $DIGITAL_TODD_HOME/speaker_auth.json
  (default ~/.digital_todd/), outside the git repo, chmod 600.
- Repeated failures trigger an escalating lockout.
- A named non-Todd user is never promoted to Todd.
- If nothing is enrolled yet, behaviour is unchanged (Todd, unverified)
  and a warning is printed -- so enabling this can never lock Todd out.

Enroll / manage:
    python3 -m core.identity.speaker_auth enroll
    python3 -m core.identity.speaker_auth change
    python3 -m core.identity.speaker_auth status
"""

from __future__ import annotations

import base64
import getpass
import hashlib
import hmac
import json
import math
import os
import sys
import time
from typing import Callable, Optional, Tuple

MIN_PASSPHRASE_LEN = 8
MAX_FREE_FAILURES = 5
MAX_LOCK_SECONDS = 3600
CLI_ATTEMPTS = 3


def _home() -> str:
    return os.environ.get("DIGITAL_TODD_HOME") or os.path.join(
        os.path.expanduser("~"), ".digital_todd"
    )


def _path() -> str:
    return os.path.join(_home(), "speaker_auth.json")


def _derive(passphrase: str, salt: bytes, kdf: str) -> bytes:
    pw = passphrase.encode("utf-8")
    if kdf == "scrypt":
        return hashlib.scrypt(
            pw, salt=salt, n=2 ** 14, r=8, p=1, dklen=32
        )
    return hashlib.pbkdf2_hmac("sha256", pw, salt, 300_000, dklen=32)


def _pick_kdf() -> str:
    try:
        hashlib.scrypt(b"t", salt=b"s" * 8, n=2 ** 4, r=8, p=1, dklen=8)
        return "scrypt"
    except (AttributeError, ValueError, TypeError):
        return "pbkdf2"


def _load() -> Optional[dict]:
    path = _path()
    if not os.path.exists(path):
        return None

    try:
        with open(path, "r", encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, ValueError, UnicodeDecodeError) as exc:
        return {"_integrity_error": str(exc)}

    if not isinstance(data, dict):
        return {"_integrity_error": "authentication record root must be an object"}

    required = {"hash", "salt", "kdf", "failed", "locked_until"}
    if not required.issubset(data):
        return {"_integrity_error": "authentication record is missing required fields"}

    if (
        not isinstance(data["hash"], str)
        or not isinstance(data["salt"], str)
        or data["kdf"] not in ("scrypt", "pbkdf2")
        or not isinstance(data["failed"], int)
        or isinstance(data["failed"], bool)
        or not isinstance(data["locked_until"], (int, float))
        or isinstance(data["locked_until"], bool)
        or not math.isfinite(data["locked_until"])
    ):
        return {"_integrity_error": "authentication record contains invalid field types"}

    try:
        salt = base64.b64decode(data["salt"], validate=True)
        digest = base64.b64decode(data["hash"], validate=True)
    except (ValueError, TypeError) as exc:
        return {"_integrity_error": f"authentication hash encoding is invalid: {exc}"}

    if len(salt) != 16 or len(digest) != 32 or data["failed"] < 0:
        return {"_integrity_error": "authentication record contains invalid credential lengths or counters"}

    return data


def _save(state: dict) -> None:
    home = _home()
    os.makedirs(home, exist_ok=True)
    try:
        os.chmod(home, 0o700)
    except OSError:
        pass
    tmp = _path() + ".tmp"
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(state, fh)
    os.replace(tmp, _path())
    try:
        os.chmod(_path(), 0o600)
    except OSError:
        pass


def is_enrolled() -> bool:
    return _load() is not None


def lock_remaining() -> int:
    state = _load()
    if state is None:
        return 0
    if state.get("_integrity_error"):
        return MAX_LOCK_SECONDS
    return max(0, int(state.get("locked_until", 0) - time.time()))


def enroll(passphrase: str) -> None:
    if len(passphrase) < MIN_PASSPHRASE_LEN:
        raise ValueError(
            f"Passphrase must be at least {MIN_PASSPHRASE_LEN} characters."
        )
    kdf = _pick_kdf()
    salt = os.urandom(16)
    digest = _derive(passphrase, salt, kdf)
    _save(
        {
            "v": 1,
            "kdf": kdf,
            "salt": base64.b64encode(salt).decode(),
            "hash": base64.b64encode(digest).decode(),
            "failed": 0,
            "locked_until": 0,
            "enrolled_at": time.time(),
        }
    )


def verify(passphrase: str) -> bool:
    state = _load()
    if state is None or state.get("_integrity_error"):
        return False
    now = time.time()
    if state.get("locked_until", 0) > now:
        return False
    try:
        salt = base64.b64decode(state["salt"])
        expected = base64.b64decode(state["hash"])
        actual = _derive(passphrase, salt, state.get("kdf", "pbkdf2"))
    except (ValueError, KeyError):
        return False
    if hmac.compare_digest(actual, expected):
        if state.get("failed", 0) or state.get("locked_until", 0):
            state["failed"] = 0
            state["locked_until"] = 0
            _save(state)
        return True
    state["failed"] = int(state.get("failed", 0)) + 1
    if state["failed"] >= MAX_FREE_FAILURES:
        extra = state["failed"] - MAX_FREE_FAILURES
        state["locked_until"] = now + min(
            MAX_LOCK_SECONDS, 30 * (2 ** extra)
        )
    _save(state)
    return False


def change(old: str, new: str) -> None:
    if not verify(old):
        raise PermissionError("Current passphrase incorrect or locked.")
    enroll(new)


def resolve_cli_speaker(
    requested_name: str,
    prompt: Callable[[str], str] = getpass.getpass,
    out: Callable[[str], None] = print,
) -> Tuple[str, bool, bool]:
    """
    Returns (speaker_name, is_todd, verified).

    - Any name other than Todd -> that name, not Todd.
    - Todd + enrolled -> must pass the passphrase, else Guest.
    - Todd + not enrolled -> Todd, UNVERIFIED, with a warning.
    """
    name = (requested_name or "Todd").strip() or "Todd"

    if name.lower() != "todd":
        return name, False, False

    auth_state = _load()
    if auth_state is None:
        out(
            "[speaker] No passphrase enrolled -- this Todd session is "
            "UNVERIFIED. Run: python3 -m core.identity.speaker_auth enroll"
        )
        return "Todd", True, False

    if auth_state.get("_integrity_error"):
        out(
            "[speaker] Authentication record integrity failure. "
            "Failing closed; continuing as Guest."
        )
        return "Guest", False, False

    for _ in range(CLI_ATTEMPTS):
        wait = lock_remaining()
        if wait:
            out(f"[speaker] Locked for {wait}s after failed attempts.")
            break
        if verify(prompt("Todd passphrase: ")):
            out("[speaker] Verified: Todd.")
            return "Todd", True, True
        out("[speaker] Incorrect passphrase.")

    out(
        "[speaker] Not verified -- continuing as Guest. Private memory "
        "and Todd-only actions are disabled."
    )
    return "Guest", False, False


def _cli(argv) -> int:
    cmd = argv[1] if len(argv) > 1 else "status"
    if cmd == "status":
        print(
            f"enrolled={is_enrolled()} locked_for={lock_remaining()}s "
            f"file={_path()}"
        )
        return 0
    if cmd in ("enroll", "change"):
        old = None
        if cmd == "change" or is_enrolled():
            if not is_enrolled():
                print("Nothing enrolled yet; use: enroll")
                return 1
            old = getpass.getpass("Current passphrase: ")
        a = getpass.getpass("New passphrase: ")
        b = getpass.getpass("Repeat new passphrase: ")
        if a != b:
            print("Passphrases do not match.")
            return 1
        try:
            if old is not None:
                change(old, a)
            else:
                enroll(a)
        except (ValueError, PermissionError) as exc:
            print(f"Failed: {exc}")
            return 1
        print("Passphrase saved (hashed, outside the repo).")
        return 0
    print("Usage: python3 -m core.identity.speaker_auth "
          "[enroll|change|status]")
    return 1


if __name__ == "__main__":
    sys.exit(_cli(sys.argv))

#!/usr/bin/env python3
"""
Patch 037 -- real speaker verification + hash-chained identity journal.

Run from the repo root:  python3 patch_037_speaker_auth_identity_journal.py

Adds   core/identity/speaker_auth.py, core/identity/identity_journal.py,
       tests/test_speaker_auth_and_journal.py
Edits  interfaces/cli/digital_todd.py   (passphrase gate, session log)
       interfaces/web/server.py         (passphrase gate, session log)
       core/intelligence/model_bridge.py(journal line, Todd-only)
       runtime/conversation/engine.py   (journal writes: remember/decision/lesson/milestone)
       data/self/self_model.json        (stale limitation fixed, version bump)
       .gitignore                       (journal stays private)
Idempotent. Originals saved as <file>.037.bak. Aborts on any anchor miss
without leaving partial edits.
"""
import json, os, py_compile, shutil, subprocess, sys

NEW_FILES = {'core/identity/speaker_auth.py': '"""\ncore/identity/speaker_auth.py\n\nReal speaker verification: decides whether the person at the keyboard\nis Todd (passphrase-verified) or someone else (Guest).\n\n- Passphrase is stored ONLY as a salted KDF hash (scrypt, falling back\n  to PBKDF2-SHA256) in $DIGITAL_TODD_HOME/speaker_auth.json\n  (default ~/.digital_todd/), outside the git repo, chmod 600.\n- Repeated failures trigger an escalating lockout.\n- A named non-Todd user is never promoted to Todd.\n- If nothing is enrolled yet, behaviour is unchanged (Todd, unverified)\n  and a warning is printed -- so enabling this can never lock Todd out.\n\nEnroll / manage:\n    python3 -m core.identity.speaker_auth enroll\n    python3 -m core.identity.speaker_auth change\n    python3 -m core.identity.speaker_auth status\n"""\n\nfrom __future__ import annotations\n\nimport base64\nimport getpass\nimport hashlib\nimport hmac\nimport json\nimport os\nimport sys\nimport time\nfrom typing import Callable, Optional, Tuple\n\nMIN_PASSPHRASE_LEN = 8\nMAX_FREE_FAILURES = 5\nMAX_LOCK_SECONDS = 3600\nCLI_ATTEMPTS = 3\n\n\ndef _home() -> str:\n    return os.environ.get("DIGITAL_TODD_HOME") or os.path.join(\n        os.path.expanduser("~"), ".digital_todd"\n    )\n\n\ndef _path() -> str:\n    return os.path.join(_home(), "speaker_auth.json")\n\n\ndef _derive(passphrase: str, salt: bytes, kdf: str) -> bytes:\n    pw = passphrase.encode("utf-8")\n    if kdf == "scrypt":\n        return hashlib.scrypt(\n            pw, salt=salt, n=2 ** 14, r=8, p=1, dklen=32\n        )\n    return hashlib.pbkdf2_hmac("sha256", pw, salt, 300_000, dklen=32)\n\n\ndef _pick_kdf() -> str:\n    try:\n        hashlib.scrypt(b"t", salt=b"s" * 8, n=2 ** 4, r=8, p=1, dklen=8)\n        return "scrypt"\n    except (AttributeError, ValueError, TypeError):\n        return "pbkdf2"\n\n\ndef _load() -> Optional[dict]:\n    try:\n        with open(_path(), "r", encoding="utf-8") as fh:\n            data = json.load(fh)\n        if isinstance(data, dict) and "hash" in data and "salt" in data:\n            return data\n    except (OSError, ValueError):\n        pass\n    return None\n\n\ndef _save(state: dict) -> None:\n    home = _home()\n    os.makedirs(home, exist_ok=True)\n    try:\n        os.chmod(home, 0o700)\n    except OSError:\n        pass\n    tmp = _path() + ".tmp"\n    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)\n    with os.fdopen(fd, "w", encoding="utf-8") as fh:\n        json.dump(state, fh)\n    os.replace(tmp, _path())\n    try:\n        os.chmod(_path(), 0o600)\n    except OSError:\n        pass\n\n\ndef is_enrolled() -> bool:\n    return _load() is not None\n\n\ndef lock_remaining() -> int:\n    state = _load()\n    if not state:\n        return 0\n    return max(0, int(state.get("locked_until", 0) - time.time()))\n\n\ndef enroll(passphrase: str) -> None:\n    if len(passphrase) < MIN_PASSPHRASE_LEN:\n        raise ValueError(\n            f"Passphrase must be at least {MIN_PASSPHRASE_LEN} characters."\n        )\n    kdf = _pick_kdf()\n    salt = os.urandom(16)\n    digest = _derive(passphrase, salt, kdf)\n    _save(\n        {\n            "v": 1,\n            "kdf": kdf,\n            "salt": base64.b64encode(salt).decode(),\n            "hash": base64.b64encode(digest).decode(),\n            "failed": 0,\n            "locked_until": 0,\n            "enrolled_at": time.time(),\n        }\n    )\n\n\ndef verify(passphrase: str) -> bool:\n    state = _load()\n    if not state:\n        return False\n    now = time.time()\n    if state.get("locked_until", 0) > now:\n        return False\n    try:\n        salt = base64.b64decode(state["salt"])\n        expected = base64.b64decode(state["hash"])\n        actual = _derive(passphrase, salt, state.get("kdf", "pbkdf2"))\n    except (ValueError, KeyError):\n        return False\n    if hmac.compare_digest(actual, expected):\n        if state.get("failed", 0) or state.get("locked_until", 0):\n            state["failed"] = 0\n            state["locked_until"] = 0\n            _save(state)\n        return True\n    state["failed"] = int(state.get("failed", 0)) + 1\n    if state["failed"] >= MAX_FREE_FAILURES:\n        extra = state["failed"] - MAX_FREE_FAILURES\n        state["locked_until"] = now + min(\n            MAX_LOCK_SECONDS, 30 * (2 ** extra)\n        )\n    _save(state)\n    return False\n\n\ndef change(old: str, new: str) -> None:\n    if not verify(old):\n        raise PermissionError("Current passphrase incorrect or locked.")\n    enroll(new)\n\n\ndef resolve_cli_speaker(\n    requested_name: str,\n    prompt: Callable[[str], str] = getpass.getpass,\n    out: Callable[[str], None] = print,\n) -> Tuple[str, bool, bool]:\n    """\n    Returns (speaker_name, is_todd, verified).\n\n    - Any name other than Todd -> that name, not Todd.\n    - Todd + enrolled -> must pass the passphrase, else Guest.\n    - Todd + not enrolled -> Todd, UNVERIFIED, with a warning.\n    """\n    name = (requested_name or "Todd").strip() or "Todd"\n\n    if name.lower() != "todd":\n        return name, False, False\n\n    if not is_enrolled():\n        out(\n            "[speaker] No passphrase enrolled -- this Todd session is "\n            "UNVERIFIED. Run: python3 -m core.identity.speaker_auth enroll"\n        )\n        return "Todd", True, False\n\n    for _ in range(CLI_ATTEMPTS):\n        wait = lock_remaining()\n        if wait:\n            out(f"[speaker] Locked for {wait}s after failed attempts.")\n            break\n        if verify(prompt("Todd passphrase: ")):\n            out("[speaker] Verified: Todd.")\n            return "Todd", True, True\n        out("[speaker] Incorrect passphrase.")\n\n    out(\n        "[speaker] Not verified -- continuing as Guest. Private memory "\n        "and Todd-only actions are disabled."\n    )\n    return "Guest", False, False\n\n\ndef _cli(argv) -> int:\n    cmd = argv[1] if len(argv) > 1 else "status"\n    if cmd == "status":\n        print(\n            f"enrolled={is_enrolled()} locked_for={lock_remaining()}s "\n            f"file={_path()}"\n        )\n        return 0\n    if cmd in ("enroll", "change"):\n        old = None\n        if cmd == "change" or is_enrolled():\n            if not is_enrolled():\n                print("Nothing enrolled yet; use: enroll")\n                return 1\n            old = getpass.getpass("Current passphrase: ")\n        a = getpass.getpass("New passphrase: ")\n        b = getpass.getpass("Repeat new passphrase: ")\n        if a != b:\n            print("Passphrases do not match.")\n            return 1\n        try:\n            if old is not None:\n                change(old, a)\n            else:\n                enroll(a)\n        except (ValueError, PermissionError) as exc:\n            print(f"Failed: {exc}")\n            return 1\n        print("Passphrase saved (hashed, outside the repo).")\n        return 0\n    print("Usage: python3 -m core.identity.speaker_auth "\n          "[enroll|change|status]")\n    return 1\n\n\nif __name__ == "__main__":\n    sys.exit(_cli(sys.argv))\n', 'core/identity/identity_journal.py': '"""\ncore/identity/identity_journal.py\n\nAppend-only, hash-chained journal of Digital Todd\'s own growth with\nTodd: sessions, decisions, lessons, milestones, corrections, facts.\n\n- Stored at data/identity/journal.jsonl (override: DIGITAL_TODD_JOURNAL).\n  Git-ignored: it holds Todd\'s private decisions.\n- Each entry carries the previous entry\'s hash, so edits or deletions\n  in the middle are detectable via verify_chain().\n- prompt_line() feeds a compact summary into Todd-only prompts, so the\n  identity visibly accumulates across sessions.\n- Only call record() for verified-Todd speakers (callers enforce this).\n"""\n\nfrom __future__ import annotations\n\nimport hashlib\nimport json\nimport os\nimport sys\nimport time\nfrom typing import List, Optional, Tuple\n\nKINDS = {\n    "session", "milestone", "decision", "lesson",\n    "correction", "preference", "fact",\n}\nMAX_TEXT = 2000\n\n_BASE_DIR = os.path.dirname(\n    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))\n)\n\n\ndef _default_path() -> str:\n    return os.environ.get("DIGITAL_TODD_JOURNAL") or os.path.join(\n        _BASE_DIR, "data", "identity", "journal.jsonl"\n    )\n\n\ndef _digest(entry: dict) -> str:\n    body = {k: entry[k] for k in\n            ("seq", "ts", "kind", "text", "source", "prev")}\n    raw = json.dumps(body, sort_keys=True, ensure_ascii=False)\n    return hashlib.sha256(raw.encode("utf-8")).hexdigest()\n\n\nclass IdentityJournal:\n    def __init__(self, path: Optional[str] = None):\n        self.path = path or _default_path()\n\n    def _read(self) -> List[dict]:\n        entries: List[dict] = []\n        try:\n            with open(self.path, "r", encoding="utf-8") as fh:\n                for line in fh:\n                    line = line.strip()\n                    if not line:\n                        continue\n                    try:\n                        entries.append(json.loads(line))\n                    except ValueError:\n                        continue\n        except OSError:\n            pass\n        return entries\n\n    def record(self, kind: str, text: str, source: str = "todd") -> dict:\n        if kind not in KINDS:\n            raise ValueError(f"Unknown journal kind: {kind}")\n        text = (text or "").strip()[:MAX_TEXT]\n        if not text:\n            raise ValueError("Empty journal text.")\n        entries = self._read()\n        last = entries[-1] if entries else None\n        entry = {\n            "seq": (last["seq"] + 1) if last else 1,\n            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),\n            "kind": kind,\n            "text": text,\n            "source": source,\n            "prev": last["hash"] if last else "GENESIS",\n        }\n        entry["hash"] = _digest(entry)\n        os.makedirs(os.path.dirname(self.path), exist_ok=True)\n        with open(self.path, "a", encoding="utf-8") as fh:\n            fh.write(json.dumps(entry, ensure_ascii=False) + "\\n")\n        return entry\n\n    def verify_chain(self) -> Tuple[bool, int, str]:\n        entries = self._read()\n        prev = "GENESIS"\n        for i, e in enumerate(entries, start=1):\n            try:\n                if e["prev"] != prev or e["seq"] != i \\\n                        or _digest(e) != e["hash"]:\n                    return False, len(entries), f"break at entry {i}"\n            except KeyError:\n                return False, len(entries), f"malformed entry {i}"\n            prev = e["hash"]\n        return True, len(entries), "ok"\n\n    def stats(self) -> dict:\n        entries = self._read()\n        return {\n            "entries": len(entries),\n            "sessions": sum(1 for e in entries if e.get("kind") == "session"),\n            "first_ts": entries[0]["ts"] if entries else None,\n        }\n\n    def prompt_line(self, n: int = 3, max_chars: int = 380) -> str:\n        entries = self._read()\n        if not entries:\n            return ""\n        s = self.stats()\n        notable = [e for e in entries if e.get("kind") != "session"][-n:]\n        head = (\n            f"IDENTITY JOURNAL (your own growth with Todd): "\n            f"{s[\'sessions\']} sessions and {s[\'entries\']} entries since "\n            f"{s[\'first_ts\'][:10]}."\n        )\n        if not notable:\n            return head\n        lines = [\n            f"- [{e[\'kind\']}] {e[\'text\'][:90]}" for e in notable\n        ]\n        out = head + " Most recent: " + " ".join(lines)\n        return out[:max_chars]\n\n\ndef record_session(is_todd: bool, verified: bool, source: str) -> None:\n    """Log a Todd session opening. Never raises; failures go to stderr."""\n    if not is_todd:\n        return\n    try:\n        IdentityJournal().record(\n            "session",\n            "verified Todd session" if verified\n            else "UNVERIFIED Todd session",\n            source=source,\n        )\n    except Exception as exc:  # journal must never break a session\n        print(f"[journal] session write failed: {exc}", file=sys.stderr)\n', 'tests/test_speaker_auth_and_journal.py': 'import os\nimport stat\nimport tempfile\nimport time\nimport unittest\n\nfrom core.identity import speaker_auth as sa\nfrom core.identity.identity_journal import IdentityJournal\n\n\nclass SpeakerAuthTests(unittest.TestCase):\n    def setUp(self):\n        self.tmp = tempfile.TemporaryDirectory()\n        self._old = os.environ.get("DIGITAL_TODD_HOME")\n        os.environ["DIGITAL_TODD_HOME"] = self.tmp.name\n\n    def tearDown(self):\n        if self._old is None:\n            os.environ.pop("DIGITAL_TODD_HOME", None)\n        else:\n            os.environ["DIGITAL_TODD_HOME"] = self._old\n        self.tmp.cleanup()\n\n    def test_enroll_verify_and_file_mode(self):\n        self.assertFalse(sa.is_enrolled())\n        sa.enroll("correct horse battery")\n        self.assertTrue(sa.verify("correct horse battery"))\n        self.assertFalse(sa.verify("wrong passphrase"))\n        mode = stat.S_IMODE(os.stat(sa._path()).st_mode)\n        self.assertEqual(mode, 0o600)\n        with open(sa._path()) as fh:\n            self.assertNotIn("correct horse", fh.read())\n\n    def test_short_passphrase_rejected(self):\n        with self.assertRaises(ValueError):\n            sa.enroll("short")\n\n    def test_lockout_after_repeated_failures(self):\n        sa.enroll("correct horse battery")\n        for _ in range(sa.MAX_FREE_FAILURES):\n            sa.verify("nope nope nope")\n        self.assertGreater(sa.lock_remaining(), 0)\n        self.assertFalse(sa.verify("correct horse battery"))\n\n    def test_change_requires_old(self):\n        sa.enroll("correct horse battery")\n        with self.assertRaises(PermissionError):\n            sa.change("bad old value", "new passphrase 1")\n        sa.change("correct horse battery", "new passphrase 1")\n        self.assertTrue(sa.verify("new passphrase 1"))\n\n    def test_named_guest_never_todd(self):\n        sa.enroll("correct horse battery")\n        self.assertEqual(\n            sa.resolve_cli_speaker("Alice", out=lambda m: None),\n            ("Alice", False, False),\n        )\n\n    def test_todd_not_enrolled_is_unverified_todd_with_warning(self):\n        msgs = []\n        res = sa.resolve_cli_speaker("todd", out=msgs.append)\n        self.assertEqual(res, ("Todd", True, False))\n        self.assertTrue(any("UNVERIFIED" in m for m in msgs))\n\n    def test_todd_enrolled_correct_and_wrong(self):\n        sa.enroll("correct horse battery")\n        ok = sa.resolve_cli_speaker(\n            "Todd", prompt=lambda p: "correct horse battery",\n            out=lambda m: None)\n        self.assertEqual(ok, ("Todd", True, True))\n        bad = sa.resolve_cli_speaker(\n            "Todd", prompt=lambda p: "guess guess", out=lambda m: None)\n        self.assertEqual(bad, ("Guest", False, False))\n\n\nclass JournalTests(unittest.TestCase):\n    def setUp(self):\n        self.tmp = tempfile.TemporaryDirectory()\n        self.path = os.path.join(self.tmp.name, "j.jsonl")\n        self.j = IdentityJournal(self.path)\n\n    def tearDown(self):\n        self.tmp.cleanup()\n\n    def test_chain_and_stats(self):\n        self.j.record("session", "verified Todd session")\n        self.j.record("decision", "Use SD card for model storage")\n        self.j.record("lesson", "Audit before editing")\n        ok, n, why = self.j.verify_chain()\n        self.assertTrue(ok, why)\n        self.assertEqual(n, 3)\n        self.assertEqual(self.j.stats()["sessions"], 1)\n\n    def test_tamper_detected(self):\n        self.j.record("decision", "original decision text")\n        self.j.record("lesson", "second entry")\n        with open(self.path) as fh:\n            raw = fh.read()\n        with open(self.path, "w") as fh:\n            fh.write(raw.replace("original decision", "altered decision"))\n        ok, _, why = self.j.verify_chain()\n        self.assertFalse(ok)\n        self.assertIn("break", why)\n\n    def test_prompt_line_bounded_and_skips_sessions(self):\n        self.assertEqual(self.j.prompt_line(), "")\n        for i in range(10):\n            self.j.record("session", "s")\n        self.j.record("milestone", "x" * 500)\n        line = self.j.prompt_line()\n        self.assertLessEqual(len(line), 380)\n        self.assertIn("11 entries", line)\n        self.assertIn("10 sessions", line)\n\n    def test_bad_kind_and_empty_rejected(self):\n        with self.assertRaises(ValueError):\n            self.j.record("nonsense", "x")\n        with self.assertRaises(ValueError):\n            self.j.record("fact", "   ")\n\n\nclass PromptWiringTests(unittest.TestCase):\n    """Journal text appears for Todd and never for non-Todd speakers."""\n\n    def test_todd_only(self):\n        tmp = tempfile.TemporaryDirectory()\n        old = os.environ.get("DIGITAL_TODD_JOURNAL")\n        os.environ["DIGITAL_TODD_JOURNAL"] = os.path.join(tmp.name, "j")\n        try:\n            IdentityJournal().record("decision", "SECRET-MARKER-42")\n            from core.intelligence.model_bridge import ModelBridge\n            mb = ModelBridge()\n            mb.set_speaker("Todd", True)\n            self.assertIn("SECRET-MARKER-42", mb._runtime_system_prompt())\n            mb.set_speaker("Guest", False)\n            self.assertNotIn("SECRET-MARKER-42", mb._runtime_system_prompt())\n        finally:\n            if old is None:\n                os.environ.pop("DIGITAL_TODD_JOURNAL", None)\n            else:\n                os.environ["DIGITAL_TODD_JOURNAL"] = old\n            tmp.cleanup()\n\n\nif __name__ == "__main__":\n    unittest.main()\n'}

EDITS = [
 ("interfaces/cli/digital_todd.py",
  """    is_todd = args.user.strip().lower() == "todd"

    engine = ConversationEngine(
        speaker_name=args.user,
        is_todd=is_todd,
    )
""",
  """    from core.identity.speaker_auth import resolve_cli_speaker
    from core.identity.identity_journal import record_session

    speaker_name, is_todd, verified = resolve_cli_speaker(args.user)

    engine = ConversationEngine(
        speaker_name=speaker_name,
        is_todd=is_todd,
    )

    record_session(is_todd, verified, "cli")
""", "resolve_cli_speaker"),
 ("interfaces/web/server.py",
  """    DigitalToddHandler.engine = ConversationEngine()
""",
  """    from core.identity.speaker_auth import resolve_cli_speaker
    from core.identity.identity_journal import record_session

    speaker_name, is_todd, verified = resolve_cli_speaker("Todd")
    DigitalToddHandler.engine = ConversationEngine(
        speaker_name=speaker_name, is_todd=is_todd
    )
    record_session(is_todd, verified, "web")
""", "resolve_cli_speaker"),
 ("core/intelligence/model_bridge.py",
  """        profile_line = (
            self.todd_profile.as_prompt_line()
            if self.speaker.is_todd
            else ""
        )
""",
  """        profile_line = (
            self.todd_profile.as_prompt_line()
            if self.speaker.is_todd
            else ""
        )

        journal_line = ""
        if self.speaker.is_todd:
            try:
                from core.identity.identity_journal import (
                    IdentityJournal
                )
                journal_line = IdentityJournal().prompt_line()
            except Exception:
                journal_line = ""
""", "journal_line = \"\""),
 ("core/intelligence/model_bridge.py",
  "{profile_line}\n\nFACTS:",
  "{profile_line}\n\n{journal_line}\n\nFACTS:", "{journal_line}"),
 ("runtime/conversation/engine.py",
  """                profile.record_idea(fact, tag="remembered_fact")
""",
  """                profile.record_idea(fact, tag="remembered_fact")

                try:
                    from core.identity.identity_journal import (
                        IdentityJournal
                    )
                    IdentityJournal().record("fact", fact)
                except Exception as _jexc:
                    import sys as _jsys
                    print(
                        f"[journal] write failed: {_jexc}",
                        file=_jsys.stderr,
                    )
""", "IdentityJournal().record(\"fact\""),
 ("runtime/conversation/engine.py",
  """        # --------------------------------
        # LIVE GOLD TRADING REQUESTS
        # --------------------------------
""",
  """        # --------------------------------
        # IDENTITY JOURNAL -- TODD-ONLY ENTRIES
        # --------------------------------

        if self._speaker_is_todd():

            for _prefix, _kind in (
                ("decision:", "decision"),
                ("lesson:", "lesson"),
                ("milestone:", "milestone"),
            ):

                if text.startswith(_prefix):

                    _entry = message[len(_prefix):].strip()

                    if not _entry:
                        return (
                            f"Nothing after '{_prefix}' -- "
                            "say what to log."
                        )

                    try:
                        from core.identity.identity_journal import (
                            IdentityJournal
                        )
                        _row = IdentityJournal().record(
                            _kind, _entry
                        )
                    except Exception as _jexc:
                        return f"Could not write to my journal: {_jexc}"

                    return (
                        f"Logged as a {_kind} (entry #{_row['seq']}). "
                        "It is part of my identity journal now and "
                        "carries into future sessions."
                    )

        # --------------------------------
        # LIVE GOLD TRADING REQUESTS
        # --------------------------------
""", "IDENTITY JOURNAL -- TODD-ONLY ENTRIES"),
]


def fail(msg):
    print("ABORT:", msg)
    sys.exit(1)


if not os.path.exists("run_digital_todd.py"):
    fail("run from the digital-todd-genesis repo root")

# ---- dry-run all anchors first (no partial edits) ----
pending = []
for path, old, new, marker in EDITS:
    if not os.path.exists(path):
        fail(f"missing file {path}")
    src = open(path, encoding="utf-8").read()
    if marker in src:
        print("SKIP (already applied):", path, "|", marker[:30])
        continue
    if src.count(old) != 1:
        fail(f"anchor not found exactly once in {path}: {old[:50]!r}")
    pending.append((path, old, new))

for path, old, new in pending:
    cur = open(path, encoding="utf-8").read()
    bak = path + ".037.bak"
    if not os.path.exists(bak):
        shutil.copy2(path, bak)
    # same-file edits apply sequentially against fresh content
    open(path, "w", encoding="utf-8").write(cur.replace(old, new, 1))
    print("EDIT:", path)

for path, content in NEW_FILES.items():
    if os.path.exists(path) and open(path, encoding="utf-8").read() == content:
        print("SKIP (identical):", path)
        continue
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write(content)
    print("WRITE:", path)

# ---- self-model: stale limitation + version ----
sm = "data/self/self_model.json"
if os.path.exists(sm):
    d = json.load(open(sm, encoding="utf-8"))
    lim = d.get("known_limitations", [])
    changed = False
    if "no_foundation_model" in lim:
        lim = ["small_local_model_1_5b" if x == "no_foundation_model" else x for x in lim]
        d["known_limitations"] = lim
        changed = True
    if d.get("version") == "0.7":
        d["version"] = "0.8"
        changed = True
    if changed:
        json.dump(d, open(sm, "w", encoding="utf-8"), indent=2)
        print("EDIT:", sm)

# ---- gitignore ----
gi = ".gitignore"
line = "data/identity/journal.jsonl"
cur = open(gi, encoding="utf-8").read() if os.path.exists(gi) else ""
if line not in cur:
    open(gi, "a", encoding="utf-8").write(
        ("\n" if cur and not cur.endswith("\n") else "")
        + "# private identity journal\n" + line + "\n")
    print("EDIT:", gi)

# ---- verify ----
for p in [e[0] for e in EDITS] + list(NEW_FILES):
    if p.endswith(".py"):
        py_compile.compile(p, doraise=True)
print("COMPILE: ok")
r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_*.py"],
                   capture_output=True, text=True)
tail = (r.stderr or r.stdout).strip().splitlines()[-4:]
print("TESTS:", " | ".join(tail))
if r.returncode != 0:
    print("TESTS FAILED -- restore with: for f in $(find . -name '*.037.bak'); do cp \"$f\" \"${f%.037.bak}\"; done")
    sys.exit(2)
print("PATCH 037 OK")
print("Next: python3 -m core.identity.speaker_auth enroll")

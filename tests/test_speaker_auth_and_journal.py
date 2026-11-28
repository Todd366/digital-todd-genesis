import os
import stat
import tempfile
import time
import unittest

from core.identity import speaker_auth as sa
from core.identity.identity_journal import IdentityJournal


class SpeakerAuthTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self._old = os.environ.get("DIGITAL_TODD_HOME")
        os.environ["DIGITAL_TODD_HOME"] = self.tmp.name

    def tearDown(self):
        if self._old is None:
            os.environ.pop("DIGITAL_TODD_HOME", None)
        else:
            os.environ["DIGITAL_TODD_HOME"] = self._old
        self.tmp.cleanup()

    def test_enroll_verify_and_file_mode(self):
        self.assertFalse(sa.is_enrolled())
        sa.enroll("correct horse battery")
        self.assertTrue(sa.verify("correct horse battery"))
        self.assertFalse(sa.verify("wrong passphrase"))
        mode = stat.S_IMODE(os.stat(sa._path()).st_mode)
        self.assertEqual(mode, 0o600)
        with open(sa._path()) as fh:
            self.assertNotIn("correct horse", fh.read())

    def test_short_passphrase_rejected(self):
        with self.assertRaises(ValueError):
            sa.enroll("short")

    def test_lockout_after_repeated_failures(self):
        sa.enroll("correct horse battery")
        for _ in range(sa.MAX_FREE_FAILURES):
            sa.verify("nope nope nope")
        self.assertGreater(sa.lock_remaining(), 0)
        self.assertFalse(sa.verify("correct horse battery"))

    def test_change_requires_old(self):
        sa.enroll("correct horse battery")
        with self.assertRaises(PermissionError):
            sa.change("bad old value", "new passphrase 1")
        sa.change("correct horse battery", "new passphrase 1")
        self.assertTrue(sa.verify("new passphrase 1"))

    def test_named_guest_never_todd(self):
        sa.enroll("correct horse battery")
        self.assertEqual(
            sa.resolve_cli_speaker("Alice", out=lambda m: None),
            ("Alice", False, False),
        )

    def test_todd_not_enrolled_is_unverified_todd_with_warning(self):
        msgs = []
        res = sa.resolve_cli_speaker("todd", out=msgs.append)
        self.assertEqual(res, ("Todd", True, False))
        self.assertTrue(any("UNVERIFIED" in m for m in msgs))

    def test_todd_enrolled_correct_and_wrong(self):
        sa.enroll("correct horse battery")
        ok = sa.resolve_cli_speaker(
            "Todd", prompt=lambda p: "correct horse battery",
            out=lambda m: None)
        self.assertEqual(ok, ("Todd", True, True))
        bad = sa.resolve_cli_speaker(
            "Todd", prompt=lambda p: "guess guess", out=lambda m: None)
        self.assertEqual(bad, ("Guest", False, False))


class JournalTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "j.jsonl")
        self.j = IdentityJournal(self.path)

    def tearDown(self):
        self.tmp.cleanup()

    def test_chain_and_stats(self):
        self.j.record("session", "verified Todd session")
        self.j.record("decision", "Use SD card for model storage")
        self.j.record("lesson", "Audit before editing")
        ok, n, why = self.j.verify_chain()
        self.assertTrue(ok, why)
        self.assertEqual(n, 3)
        self.assertEqual(self.j.stats()["sessions"], 1)

    def test_tamper_detected(self):
        self.j.record("decision", "original decision text")
        self.j.record("lesson", "second entry")
        with open(self.path) as fh:
            raw = fh.read()
        with open(self.path, "w") as fh:
            fh.write(raw.replace("original decision", "altered decision"))
        ok, _, why = self.j.verify_chain()
        self.assertFalse(ok)
        self.assertIn("break", why)

    def test_prompt_line_bounded_and_skips_sessions(self):
        self.assertEqual(self.j.prompt_line(), "")
        for i in range(10):
            self.j.record("session", "s")
        self.j.record("milestone", "x" * 500)
        line = self.j.prompt_line()
        self.assertLessEqual(len(line), 260)
        self.assertIn("11 entries", line)
        self.assertIn("10 sessions", line)

    def test_bad_kind_and_empty_rejected(self):
        with self.assertRaises(ValueError):
            self.j.record("nonsense", "x")
        with self.assertRaises(ValueError):
            self.j.record("fact", "   ")


class PromptWiringTests(unittest.TestCase):
    """Journal text appears for Todd and never for non-Todd speakers."""

    def test_todd_only(self):
        tmp = tempfile.TemporaryDirectory()
        old = os.environ.get("DIGITAL_TODD_JOURNAL")
        os.environ["DIGITAL_TODD_JOURNAL"] = os.path.join(tmp.name, "j")
        try:
            IdentityJournal().record("decision", "SECRET-MARKER-42")
            from core.intelligence.model_bridge import ModelBridge
            mb = ModelBridge()
            mb.set_speaker("Todd", True)
            self.assertIn("SECRET-MARKER-42", mb._runtime_system_prompt())
            mb.set_speaker("Guest", False)
            self.assertNotIn("SECRET-MARKER-42", mb._runtime_system_prompt())
        finally:
            if old is None:
                os.environ.pop("DIGITAL_TODD_JOURNAL", None)
            else:
                os.environ["DIGITAL_TODD_JOURNAL"] = old
            tmp.cleanup()


if __name__ == "__main__":
    unittest.main()

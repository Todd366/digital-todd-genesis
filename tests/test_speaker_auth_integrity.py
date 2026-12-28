import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import core.identity.speaker_auth as speaker_auth


class SpeakerAuthIntegrityTests(unittest.TestCase):
    def test_corrupt_auth_record_fails_closed_to_guest(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "speaker_auth.json"
            path.write_bytes(b'{"hash": broken')

            with patch.object(speaker_auth, "_path", return_value=str(path)):
                self.assertTrue(speaker_auth.is_enrolled())
                self.assertFalse(speaker_auth.verify("anything"))
                self.assertEqual(speaker_auth.lock_remaining(), speaker_auth.MAX_LOCK_SECONDS)

                messages = []
                speaker, is_todd, verified = speaker_auth.resolve_cli_speaker(
                    "Todd",
                    prompt=lambda _: self.fail("corrupt auth must not prompt"),
                    out=messages.append,
                )

            self.assertEqual((speaker, is_todd, verified), ("Guest", False, False))
            self.assertTrue(any("integrity failure" in item for item in messages))
            self.assertEqual(path.read_bytes(), b'{"hash": broken')

    def test_missing_auth_record_keeps_unverified_first_enrollment_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "speaker_auth.json"
            messages = []

            with patch.object(speaker_auth, "_path", return_value=str(path)):
                result = speaker_auth.resolve_cli_speaker(
                    "Todd",
                    out=messages.append,
                )

            self.assertEqual(result, ("Todd", True, False))
            self.assertFalse(path.exists())
            self.assertTrue(any("UNVERIFIED" in item for item in messages))

    def test_valid_enrollment_still_verifies(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "speaker_auth.json"
            home = Path(tmp) / "home"

            with (
                patch.object(speaker_auth, "_path", return_value=str(path)),
                patch.object(speaker_auth, "_home", return_value=str(home)),
            ):
                speaker_auth.enroll("correct horse battery staple")
                self.assertTrue(speaker_auth.is_enrolled())
                self.assertTrue(speaker_auth.verify("correct horse battery staple"))

            self.assertTrue(path.exists())


if __name__ == "__main__":
    unittest.main()

import tempfile
import unittest
from pathlib import Path

from core.identity.identity_journal import IdentityJournal


class IdentityJournalIntegrityTests(unittest.TestCase):
    def test_valid_journal_records_and_hash_chain(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "journal.jsonl"
            journal = IdentityJournal(str(path))

            journal.record("fact", "Digital Todd is local-first")
            journal.record("lesson", "Preserve evidence")

            valid, count, message = journal.verify_chain()
            self.assertTrue(valid, message)
            self.assertEqual(count, 2)
            self.assertEqual(journal.stats()["read_errors"], [])
            self.assertTrue(journal.stats()["chain_valid"])

    def test_malformed_record_blocks_append_and_invalidates_chain(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "journal.jsonl"
            journal = IdentityJournal(str(path))
            journal.record("fact", "kept")
            original = path.read_bytes() + b"{malformed}\n"
            path.write_bytes(original)

            with self.assertRaisesRegex(RuntimeError, "writes are blocked"):
                journal.record("lesson", "new record")

            valid, count, message = journal.verify_chain()
            self.assertFalse(valid)
            self.assertEqual(count, 1)
            self.assertIn("invalid journal records", message)
            self.assertEqual(path.read_bytes(), original)

    def test_unreadable_only_journal_still_surfaces_warning(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "journal.jsonl"
            path.write_bytes(b"\\xff\\n")

            journal = IdentityJournal(str(path))

            self.assertIn("INTEGRITY WARNING", journal.prompt_line())

    def test_hash_chain_tampering_blocks_future_append(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "journal.jsonl"
            journal = IdentityJournal(str(path))
            journal.record("fact", "original")
            journal.record("lesson", "second")

            original = path.read_bytes()
            tampered = original.replace(b"original", b"tampered", 1)
            path.write_bytes(tampered)

            with self.assertRaisesRegex(RuntimeError, "hash chain is invalid"):
                journal.record("fact", "must not append")

            self.assertFalse(journal.verify_chain()[0])
            self.assertEqual(path.read_bytes(), tampered)

    def test_invalid_utf8_is_reported_and_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "journal.jsonl"
            original = b'{"seq": 1}\n\xff\n'
            path.write_bytes(original)

            journal = IdentityJournal(str(path))
            self.assertFalse(journal.verify_chain()[0])
            self.assertTrue(journal.read_errors)
            with self.assertRaises(RuntimeError):
                journal.record("fact", "do not append")
            self.assertEqual(path.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()

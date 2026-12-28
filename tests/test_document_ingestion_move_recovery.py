import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import core.knowledge_library.document_ingestor as ingestor_module
from core.knowledge_library.document_ingestor import DocumentIngestor


class DocumentIngestionMoveRecoveryTests(unittest.TestCase):
    def _create_ingestor(self, root):
        root = Path(root)
        incoming = root / "incoming"
        processed = root / "processed"
        failed = root / "failed"
        index = root / "library_index.json"
        incoming.mkdir(parents=True, exist_ok=True)
        return DocumentIngestor(
            str(incoming),
            str(processed),
            str(failed),
            str(index),
        )

    def test_duplicate_source_is_moved_to_processed(self):
        with tempfile.TemporaryDirectory() as tmp:
            ingestor = self._create_ingestor(tmp)
            source = ingestor.incoming_path / "notes.txt"
            source.write_text("same document", encoding="utf-8")

            first = ingestor.ingest_file(source)
            self.assertEqual(first["status"], "ingested")
            self.assertFalse(source.exists())

            duplicate = ingestor.incoming_path / "notes.txt"
            duplicate.write_text("same document", encoding="utf-8")
            result = ingestor.ingest_file(duplicate)

            self.assertEqual(result["status"], "duplicate")
            self.assertFalse(duplicate.exists())
            self.assertEqual(len(list(ingestor.processed_path.iterdir())), 2)
            self.assertEqual(ingestor.index["total_ingested"], 1)
            self.assertEqual(ingestor.index["total_duplicates"], 1)

    def test_failed_move_is_retried_by_duplicate_path_without_reingestion(self):
        with tempfile.TemporaryDirectory() as tmp:
            ingestor = self._create_ingestor(tmp)
            source = ingestor.incoming_path / "notes.txt"
            source.write_text("retry this move", encoding="utf-8")

            with patch.object(
                ingestor_module.shutil,
                "move",
                side_effect=PermissionError("temporary permission failure"),
            ):
                first = ingestor.ingest_file(source)

            self.assertEqual(first["status"], "ingested")
            self.assertIn("move_error", first)
            self.assertTrue(source.exists())
            self.assertEqual(ingestor.index["total_ingested"], 1)

            second = ingestor.ingest_file(source)

            self.assertEqual(second["status"], "duplicate")
            self.assertFalse(source.exists())
            self.assertEqual(ingestor.index["total_ingested"], 1)
            self.assertEqual(ingestor.index["total_duplicates"], 1)


if __name__ == "__main__":
    unittest.main()

import json
import tempfile
import unittest
from pathlib import Path

from core.knowledge_library.document_ingestor import DocumentIngestor
from core.knowledge_library.library_index import KnowledgeLibraryIndex


class KnowledgeLibraryIntegrityTests(unittest.TestCase):
    def test_corrupt_ingestion_index_blocks_scan_and_preserves_bytes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            incoming = root / "incoming"
            processed = root / "processed"
            failed = root / "failed"
            index_path = root / "library_index.json"
            original = b'{"documents": broken'
            index_path.write_bytes(original)

            ingestor = DocumentIngestor(
                str(incoming),
                str(processed),
                str(failed),
                str(index_path),
            )

            self.assertTrue(ingestor.write_blocked)
            with self.assertRaisesRegex(RuntimeError, "ingestion is blocked"):
                ingestor.scan()
            self.assertEqual(index_path.read_bytes(), original)

    def test_corrupt_knowledge_index_blocks_rebuild(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            library_path = root / "library_index.json"
            knowledge_path = root / "knowledge_index.json"
            library_path.write_text('{"documents": {}}', encoding="utf-8")
            original = b'{"chunks": broken'
            knowledge_path.write_bytes(original)

            index = KnowledgeLibraryIndex(
                str(library_path),
                str(knowledge_path),
            )

            self.assertTrue(index.write_blocked)
            with self.assertRaisesRegex(RuntimeError, "writes are blocked"):
                index.rebuild()
            self.assertEqual(knowledge_path.read_bytes(), original)

    def test_corrupt_source_index_does_not_empty_existing_knowledge_index(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            library_path = root / "library_index.json"
            knowledge_path = root / "knowledge_index.json"
            library_original = b'{"documents": broken'
            knowledge_original = json.dumps({
                "documents": {"doc1": {"document_id": "doc1"}},
                "chunks": {"chunk1": {"content": "preserve me"}},
                "concepts": {},
                "last_rebuild": None,
                "total_chunks": 1,
                "total_concepts": 0,
            }).encode("utf-8")
            library_path.write_bytes(library_original)
            knowledge_path.write_bytes(knowledge_original)

            index = KnowledgeLibraryIndex(
                str(library_path),
                str(knowledge_path),
            )

            with self.assertRaisesRegex(RuntimeError, "source library index"):
                index.rebuild()

            self.assertEqual(library_path.read_bytes(), library_original)
            self.assertEqual(knowledge_path.read_bytes(), knowledge_original)

    def test_valid_library_rebuild_still_works(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            library_path = root / "library_index.json"
            knowledge_path = root / "knowledge_index.json"
            library_path.write_text(json.dumps({
                "documents": {
                    "doc1": {
                        "document_id": "doc1",
                        "filename": "notes.txt",
                        "content": "Digital Todd knowledge preservation",
                    }
                }
            }), encoding="utf-8")

            index = KnowledgeLibraryIndex(
                str(library_path),
                str(knowledge_path),
            )
            stats = index.rebuild()

            self.assertEqual(stats["indexed_documents"], 1)
            self.assertTrue(knowledge_path.exists())
            self.assertFalse(index.write_blocked)


if __name__ == "__main__":
    unittest.main()

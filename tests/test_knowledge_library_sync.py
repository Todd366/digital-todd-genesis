"""
Regression test for patch 011 -- synchronize() should skip the
expensive rebuild_index() call when ingest_new_documents() found
nothing new, since that runs on EVERY conversational turn via
AdaptiveGroundedOrchestrator.cycle().
"""

import unittest
from unittest.mock import MagicMock

from core.knowledge_library.library_runtime import (
    KnowledgeLibraryRuntime
)


def make_runtime_with_mocked_ingestor_and_index(ingested_count):
    rt = KnowledgeLibraryRuntime.__new__(KnowledgeLibraryRuntime)
    rt.learning_cycles = 0
    rt.documents_processed = 0
    rt.last_ingestion = None
    rt.last_rebuild = None

    rt.ingestor = MagicMock()
    rt.ingestor.ingest_all.return_value = (
        [{"status": "ingested"}] * ingested_count
    )

    rt.index = MagicMock()
    rt.index.rebuild.return_value = {"indexed_chunks": 163}

    return rt


class TestSynchronizeSkipsUnnecessaryRebuild(unittest.TestCase):

    def test_rebuild_skipped_when_nothing_new(self):
        rt = make_runtime_with_mocked_ingestor_and_index(
            ingested_count=0
        )
        result = rt.synchronize()
        rt.index.rebuild.assert_not_called()
        self.assertTrue(
            result["rebuild"]["statistics"].get("skipped")
        )

    def test_rebuild_runs_when_new_documents_ingested(self):
        rt = make_runtime_with_mocked_ingestor_and_index(
            ingested_count=2
        )
        result = rt.synchronize()
        rt.index.rebuild.assert_called_once()
        self.assertNotIn(
            "skipped", result["rebuild"]["statistics"]
        )


if __name__ == "__main__":
    unittest.main()

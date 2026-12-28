import unittest
from types import SimpleNamespace

from core.cognitive_os.adaptive_orchestrator import AdaptiveGroundedOrchestrator


class _Ledger:
    def __init__(self, entries, read_errors=None):
        self.entries = entries
        self.read_errors = read_errors or []

    def all_entries(self):
        return self.entries


class LedgerHeadRecoveryTests(unittest.TestCase):
    def test_latest_valid_entry_becomes_parent_after_restart(self):
        orchestrator = AdaptiveGroundedOrchestrator.__new__(
            AdaptiveGroundedOrchestrator
        )
        orchestrator.ledger = _Ledger([
            SimpleNamespace(entry_id="entry-1"),
            SimpleNamespace(entry_id="entry-2"),
        ], read_errors=[{"line": 3, "error": "invalid JSON"}])

        orchestrator._restore_ledger_head()

        self.assertEqual(orchestrator.last_entry_id, "entry-2")
        self.assertEqual(
            orchestrator.ledger_read_errors,
            [{"line": 3, "error": "invalid JSON"}],
        )

    def test_empty_ledger_starts_without_parent(self):
        orchestrator = AdaptiveGroundedOrchestrator.__new__(
            AdaptiveGroundedOrchestrator
        )
        orchestrator.ledger = _Ledger([])

        orchestrator._restore_ledger_head()

        self.assertIsNone(orchestrator.last_entry_id)


if __name__ == "__main__":
    unittest.main()

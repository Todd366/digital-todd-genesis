import json
import tempfile
import unittest
from pathlib import Path

from core.cognition.strategy_memory import StrategyMemory


class StrategyMemoryRecoveryTests(unittest.TestCase):
    def test_valid_strategies_survive_invalid_utf8(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "strategies.jsonl"
            first = {"name": "observe"}
            second = {"name": "verify"}
            path.write_bytes(
                json.dumps(first).encode("utf-8")
                + b"\n\xff\n"
                + json.dumps(second).encode("utf-8")
                + b"\n"
            )

            memory = StrategyMemory(str(path))
            records = memory.history()

            self.assertEqual(records, [first, second])
            self.assertEqual(memory.read_errors[0]["line"], 2)


if __name__ == "__main__":
    unittest.main()

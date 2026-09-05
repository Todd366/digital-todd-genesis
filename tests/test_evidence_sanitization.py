"""
Regression tests for patches 016 + 017.

Found live: retrieved "evidence" included a literal ANSI escape
sequence (\\x1b[A, terminal up-arrow) embedded in stored episodic
memory, plus exact-duplicate entries, because
retrieve_relevant_knowledge() fed raw memory content straight
into CognitiveWorkspace.add_evidence() with no cleaning.

Patch 016 stops new polluted input from being captured at all
(interfaces/cli/digital_todd.py). Patch 017 sanitizes and
deduplicates at the shared add_evidence() choke point used by
every evidence source, cleaning up presentation of already-
polluted historical data too.
"""

import re
import sys
import unittest

sys.path.insert(0, ".")

from core.cognitive_os.workspace.cognitive_workspace import (
    CognitiveWorkspace
)


class TestEvidenceSanitizationAndDedup(unittest.TestCase):

    def test_ansi_escape_sequence_is_stripped(self):
        ws = CognitiveWorkspace(cycle_id="t", input_text="t")
        ws.add_evidence(
            source="episodic_memory",
            content="\x1b[Ahi buddy tell me about yourself",
            confidence=0.5,
        )
        self.assertEqual(len(ws.evidence), 1)
        self.assertNotIn("\x1b", ws.evidence[0]["content"])
        self.assertEqual(
            ws.evidence[0]["content"],
            "hi buddy tell me about yourself",
        )

    def test_exact_duplicates_are_not_added_twice(self):
        ws = CognitiveWorkspace(cycle_id="t", input_text="t")
        for _ in range(3):
            ws.add_evidence(
                source="episodic_memory",
                content="ok buddy tell me about digital todd",
                confidence=0.5,
            )
        self.assertEqual(len(ws.evidence), 1)

    def test_real_polluted_transcript_data_cleans_up_correctly(self):
        ws = CognitiveWorkspace(cycle_id="t", input_text="t")
        polluted = [
            "ok buddy tell me about digital todd",
            "ok buddy tell me about digital todd",
            "\x1b[Ahi buddy please tell me about yourself, "
            "who u are",
            "\x1b[Ahi buddy please tell me about yourself, "
            "who u are",
            "ey buddy so tell me about digital todd",
            "ey buddy so tell me about digital todd",
        ]
        for p in polluted:
            ws.add_evidence(
                source="episodic_memory", content=p, confidence=0.5
            )
        self.assertEqual(len(ws.evidence), 3)
        for e in ws.evidence:
            self.assertNotIn("\x1b", e["content"])

    def test_different_sources_same_content_both_kept(self):
        # dedup is scoped to (source, content), not content alone --
        # the same fact from two different evidence sources is
        # legitimate, not a duplicate.
        ws = CognitiveWorkspace(cycle_id="t", input_text="t")
        ws.add_evidence(
            source="episodic_memory", content="same text",
            confidence=0.5,
        )
        ws.add_evidence(
            source="knowledge_graph", content="same text",
            confidence=0.5,
        )
        self.assertEqual(len(ws.evidence), 2)

    def test_empty_after_sanitization_is_not_added(self):
        ws = CognitiveWorkspace(cycle_id="t", input_text="t")
        ws.add_evidence(
            source="episodic_memory", content="\x1b[A\x1b[A",
            confidence=0.5,
        )
        self.assertEqual(len(ws.evidence), 0)


if __name__ == "__main__":
    unittest.main()

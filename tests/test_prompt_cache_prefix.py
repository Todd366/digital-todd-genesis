import os
import tempfile
import unittest
from unittest import mock


class PromptCachePrefixTests(unittest.TestCase):
    def _prompt(self, cycle, is_todd=True):
        from core.intelligence import model_bridge as mbm
        line = (
            "You are Digital Todd Genesis (X), version 0.8, on cycle "
            + str(cycle) + ". Capabilities: a. Known limitations: b. "
            "Speak naturally."
        )
        tmp = tempfile.TemporaryDirectory()
        old = os.environ.get("DIGITAL_TODD_JOURNAL")
        os.environ["DIGITAL_TODD_JOURNAL"] = os.path.join(tmp.name, "j")
        try:
            with mock.patch.object(
                mbm, "identity_as_prompt_line", return_value=line
            ):
                mb = mbm.ModelBridge()
                mb.model_name = "qwen"
                mb.set_speaker("Todd" if is_todd else "Guest", is_todd)
                return mb._runtime_system_prompt()
        finally:
            if old is None:
                os.environ.pop("DIGITAL_TODD_JOURNAL", None)
            else:
                os.environ["DIGITAL_TODD_JOURNAL"] = old
            tmp.cleanup()

    def test_prefix_stable_when_cycle_changes(self):
        a = self._prompt(100)
        b = self._prompt(2999)
        common = len(os.path.commonprefix([a, b]))
        self.assertGreaterEqual(common, int(len(a) * 0.9))

    def test_cycle_kept_but_moved_to_end(self):
        with mock.patch.dict(os.environ, {"DT_PROMPT": "full"}):
            a = self._prompt(100)
        self.assertNotIn("on cycle", a)
        self.assertIn("Cycle: 100.", a)
        self.assertGreater(a.index("Cycle: 100."), len(a) - 40)

    def test_compact_prompt_has_no_cycle_at_all(self):
        with mock.patch.dict(os.environ, {"DT_PROMPT": "compact"}):
            a = self._prompt(100)
        self.assertNotIn("Cycle", a)
        self.assertNotIn("on cycle", a)

    def test_guest_prompt_has_no_cycle_prefix_problem(self):
        a = self._prompt(100, is_todd=False)
        b = self._prompt(101, is_todd=False)
        common = len(os.path.commonprefix([a, b]))
        self.assertGreaterEqual(common, int(len(a) * 0.9))


if __name__ == "__main__":
    unittest.main()

import importlib.util
import os
import unittest


REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class ConversationQualitySuiteTests(unittest.TestCase):
    def test_offline_quality_suite_passes_model_off_baseline(self):
        path = os.path.join(REPO, "tools", "conversation_quality.py")
        spec = importlib.util.spec_from_file_location(
            "conversation_quality", path
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        summary = module.run_quality_suite()

        self.assertEqual(summary["mode"], "model-off")
        self.assertGreater(summary["passed"], 10)
        self.assertEqual(summary["failed"], 0, summary["cases"])


if __name__ == "__main__":
    unittest.main()

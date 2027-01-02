import importlib
import os
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

REPO = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))

# literals that are display text, dict keys or already file-relative (reviewed in patch 049)
ALLOW = {
    ("core/identity/identity_integrity.py", "data/identity/genesis_identity.json"),
    ("core/identity/identity_integrity.py", "docs/constitution/digital_todd_constitution_v0.1.md"),
    ("core/intelligence/model_bridge.py", "logs/llama_server.log"),
    ("core/intelligence/model_bridge.py", "logs/model_bridge.log"),
    # already anchored to the file location (os.path.join(_BASE_DIR, "data", ...))
    ("core/identity/identity_loader.py", "data"),
    ("core/identity/identity_journal.py", "data"),
    ("core/identity/portable_export.py", "data"),
    ("core/identity/portable_export.py", "data/identity/journal.jsonl"),
    ("core/identity/portable_export.py", "data/todd_profile/ideas.jsonl"),
    ("core/identity/portable_export.py", "data/todd_profile/self_created_skills.jsonl"),
    ("core/identity/portable_export.py", "data/corrections/corrections.jsonl"),
    ("core/identity/portable_export.py", "data/conversation_preferences.json"),
    ("core/identity/portable_export.py", "data/self/self_model.json"),
    # Event payload field, not a cwd-relative path.
    ("core/life/store.py", "data"),
    ("core/intelligence/bridge_diag.py", "logs"),
    ("core/intelligence/model_bridge.py", "logs"),
    # wrapped in dt_path( on the previous lines (multi-line literal)
    ("core/cognitive_os/adaptive_orchestrator.py", "data/cognitive_ledger/"),
}
LIT = re.compile(r"""(["'])((?:\./)?(?:data|logs|docs)(?:/[^"']*)?)\1""")
SCAN_DIRS = ["core", "runtime"]
SCAN_FILES = ["run_digital_todd.py", "audit_knowledge_graph_pollution.py"]
SKIP = {os.path.join("core", "trading", "analysis_types.py")}


def _py_files():
    for d in SCAN_DIRS:
        for root, dirs, files in os.walk(os.path.join(REPO, d)):
            dirs[:] = [x for x in dirs if x != "__pycache__"]
            for f in files:
                if f.endswith(".py"):
                    yield os.path.join(root, f)
    for f in SCAN_FILES:
        p = os.path.join(REPO, f)
        if os.path.exists(p):
            yield p


class DtPathTests(unittest.TestCase):
    def test_default_root_is_repo_root(self):
        from core import paths
        with patch.dict(os.environ, {}, clear=False):
            os.environ.pop("DT_ROOT", None)
            importlib.reload(paths)
            self.assertEqual(str(paths.DT_ROOT), os.path.realpath(REPO))
        importlib.reload(paths)

    def test_env_override_and_absolute_passthrough(self):
        from core import paths
        with tempfile.TemporaryDirectory() as d:
            with patch.dict(os.environ, {"DT_ROOT": d}):
                importlib.reload(paths)
                self.assertEqual(
                    paths.dt_path("data/x.json"),
                    os.path.join(os.path.realpath(d), "data", "x.json"))
                self.assertEqual(paths.dt_path("/abs/y"), "/abs/y")
        importlib.reload(paths)

    def test_no_cwd_relative_path_literals_remain(self):
        offenders = []
        for p in _py_files():
            rel = os.path.relpath(p, REPO)
            if rel in SKIP:
                continue
            with open(p, encoding="utf-8") as fh:
                for n, line in enumerate(fh, 1):
                    if line.lstrip().startswith("#"):
                        continue
                    for m in LIT.finditer(line):
                        if "dt_path(" in line:
                            continue
                        if (rel, m.group(2)) in ALLOW:
                            continue
                        offenders.append("%s:%d %s" % (rel, n, m.group(0)))
        self.assertEqual(offenders, [])

    def test_no_cwd_relative_engines_cache_literal(self):
        pat = re.compile(r"""["']engines/""")
        offenders = []
        for d in ("core", "runtime", "engines"):
            for root, dirs, files in os.walk(os.path.join(REPO, d)):
                dirs[:] = [x for x in dirs if x != "__pycache__"]
                for f in files:
                    if not f.endswith(".py"):
                        continue
                    p = os.path.join(root, f)
                    with open(p, encoding="utf-8") as fh:
                        for n, line in enumerate(fh, 1):
                            if pat.search(line) and "dt_path(" not in line:
                                offenders.append("%s:%d" % (
                                    os.path.relpath(p, REPO), n))
        self.assertEqual(offenders, [])

    def test_launch_from_other_directory_creates_no_data_dir(self):
        code = (
            "import os\n"
            "from core.knowledge.graph.knowledge_graph import KnowledgeGraph\n"
            "from core.knowledge.entities.entity_registry import EntityRegistry\n"
            "from core.cognitive_ledger.ledger import CognitiveLedger\n"
            "from core.memory.persistent_memory import PersistentMemory\n"
            "from core.goals.goal_memory import GoalMemory\n"
            "KnowledgeGraph(); EntityRegistry(); CognitiveLedger()\n"
            "PersistentMemory(); GoalMemory()\n"
            "from engines.bstm_x.core.data_engine import MarketDataEngine\n"
            "MarketDataEngine()\n"
            "print('ok')\n"
        )
        with tempfile.TemporaryDirectory() as cwd, \
                tempfile.TemporaryDirectory() as root:
            env = dict(os.environ)
            env["PYTHONPATH"] = REPO + os.pathsep + env.get("PYTHONPATH", "")
            env["DT_ROOT"] = root
            r = subprocess.run([sys.executable, "-c", code], cwd=cwd,
                               env=env, capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr[-800:])
            self.assertEqual(os.listdir(cwd), [])
            self.assertTrue(os.path.isdir(os.path.join(root, "data")))


if __name__ == "__main__":
    unittest.main()

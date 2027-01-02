#!/usr/bin/env python3
"""
tools/run_tests.py -- run the test suite against a THROW-AWAY copy of runtime state.

Closes roadmap bug B1 (tests modify tracked live data).
  - `data/` is copied to a temp directory; everything else is symlinked.
  - The suite runs with that directory as its working directory, so every
    cwd-relative path ("data/...", "logs/...") lands in the copy.
  - Journal and speaker-auth locations are redirected to the temp directory.
  - The live llama-server is made unreachable (DT_LLAMA_PORT, DT_NO_SERVER_START)
    and warm-up is disabled, so tests never call the real model.
  - Prints the 8 slowest tests (roadmap B19).
Usage (repo root):  python3 tools/run_tests.py [-v]
"""
import os
import shutil
import subprocess
import sys
import tempfile

from test_data import copy_committed_data

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

RUNNER = r"""
import sys, time, unittest
repo = sys.argv[1]
class R(unittest.TextTestResult):
    def __init__(self, *a, **k):
        super().__init__(*a, **k); self.times = []
    def startTest(self, t):
        self._t0 = time.time(); super().startTest(t)
    def stopTest(self, t):
        super().stopTest(t); self.times.append((time.time() - self._t0, str(t)))
class Runner(unittest.TextTestRunner):
    resultclass = R
suite = unittest.defaultTestLoader.discover(repo + "/tests", pattern="test_*.py", top_level_dir=repo)
res = Runner(verbosity=2 if "-v" in sys.argv else 1).run(suite)
print("SLOWEST TESTS:")
for secs, name in sorted(res.times, reverse=True)[:8]:
    print("  %7.1fs  %s" % (secs, name))
sys.exit(0 if res.wasSuccessful() else 1)
"""


def main(argv):
    tmp = tempfile.mkdtemp(prefix="dt_tests_")
    try:
        for name in os.listdir(REPO):
            if name in (".git", "logs", "__pycache__"):
                continue
            src, dst = os.path.join(REPO, name), os.path.join(tmp, name)
            if name == "data":
                copy_committed_data(REPO, tmp)
            else:
                os.symlink(src, dst)
        os.makedirs(os.path.join(tmp, "logs"))
        env = dict(os.environ)
        env["PYTHONPATH"] = REPO + os.pathsep + env.get("PYTHONPATH", "")
        env["DIGITAL_TODD_JOURNAL"] = os.path.join(tmp, "journal.jsonl")
        env["DIGITAL_TODD_HOME"] = os.path.join(tmp, "home")
        env["DT_LLAMA_PORT"] = "1"
        env["DT_NO_SERVER_START"] = "1"
        env["DT_NO_WARMUP"] = "1"
        env["DT_NO_DIAG"] = "1"
        env["DT_NO_THREAD_LOG"] = "1"
        env["DT_ROOT"] = tmp
        return subprocess.run(
            [sys.executable, "-c", RUNNER, REPO] + argv, cwd=tmp, env=env
        ).returncode
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

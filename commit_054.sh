#!/data/data/com.termux/files/usr/bin/bash
# commit_054.sh - commit code + docs (NOT runtime data) and tag a rollback point. Does not push.
cd "$HOME/digital-todd-genesis" || { echo "ABORT: repo not found"; exit 1; }
git rev-parse --git-dir >/dev/null 2>&1 || { echo "ABORT: not a git repo"; exit 1; }
grep -q "^## 15. PHASE 0" docs/ROADMAP_DIGITAL_TODD.md || { echo "ABORT: patch 054 not applied"; exit 1; }
python3 tools/run_tests.py > "$HOME/.t054.out" 2>&1; grep -E "^(Ran|OK|FAILED)" "$HOME/.t054.out"
grep -q "^OK" "$HOME/.t054.out" || { echo "ABORT: tests not OK, nothing committed"; exit 1; }
git add -A -- . ':(exclude)data' ':(exclude)logs' ':(exclude)resources' ':(exclude)archive_runtime' ':(exclude)*.bak' ':(exclude)*.gguf' ':(exclude)*.zip' ':(exclude)GIT_STATE.txt' ':(exclude)benchmarks' ':(exclude)A' ':(exclude)Reality' ':(exclude)“BSTM' ':(exclude)“This'
echo "== STAGED =="; git diff --cached --stat | tail -3
git diff --cached --quiet && { echo "Nothing to commit"; exit 0; }
git commit -q -m "Patches 037-054: precision layer, dialogue acts, recall, roadmap sections 12-15 (code+docs; runtime data excluded)" || { echo "ABORT: commit failed (git user.name/email set?)"; exit 1; }
git tag -f dt-rollback-054 >/dev/null && echo "TAGGED dt-rollback-054 at $(git rev-parse --short HEAD)"
echo "Rollback: git checkout dt-rollback-054 -- ."
echo "Data files still uncommitted (by design): $(git status --short | wc -l) entries. Push is yours: git push && git push --tags"

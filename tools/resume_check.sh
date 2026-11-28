#!/data/data/com.termux/files/usr/bin/bash
# tools/resume_check.sh -- one command that re-establishes reality ("resume").
#   bash tools/resume_check.sh            read-only checks
#   bash tools/resume_check.sh --tests    also run the ISOLATED test suite (tools/run_tests.py;
#                                         never touches live data/ -- roadmap bug B1)
cd "${DT_REPO:-$HOME/digital-todd-genesis}" || exit 1
echo "== git";   git branch --show-current; git log --oneline -3
echo "tracked files modified: $(git status --short | grep -vc '^??')  untracked: $(git status --short | grep -c '^??')"
echo "== speaker"; python3 -m core.identity.speaker_auth status
echo "== journal chain"
python3 - <<'PY'
from core.identity.identity_journal import IdentityJournal
j = IdentityJournal(); print(j.verify_chain(), j.stats())
PY
echo "== llama-server"
pgrep -a llama-server | cut -c1-110 || echo "not running"
curl -s -m 3 http://127.0.0.1:8090/health || echo "no health response"; echo
echo "== storage (KB avail)"
df -Pk "$HOME" | awk 'NR==2{print "internal", $4}'
df -Pk "$HOME/storage/external-1" 2>/dev/null | awk 'NR==2{print "sd", $4}'
echo "== bridge log"; tail -3 logs/model_bridge.log 2>/dev/null || echo "no log yet"
echo "== audit"; python3 tools/audit_graph.py . | head -6; python3 tools/audit_bugs.py | grep -E "^[A-Z]" | head -8
if [ "$1" = "--tests" ]; then echo "== tests"; python3 tools/run_tests.py 2>&1 | tail -3; fi

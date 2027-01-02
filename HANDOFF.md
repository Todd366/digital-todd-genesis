# Digital Todd — rules for any AI working here

## Before work
  git fetch origin && git status -sb
  # if behind: git pull --rebase origin main

## Protected state (skip-worktree)
These files hold Digital Todd's memory and are protected from pull/checkout overwrite.
- data/cognition/current_state.json
- data/epistemic/pending_inquiries.jsonl
- data/genesis_state/current_state.json
- data/knowledge/entities.json
- data/knowledge/knowledge_graph.json
- data/learning/learning_state.json
- data/library/knowledge_index.json
- data/library/library_index.json
- data/memory/episodic_memory.jsonl
- data/self/self_model.json
- data/todd_profile/ideas.jsonl

Do NOT git reset --hard or checkout over these. Do NOT remove skip-worktree without explicit intent.

## Large files, untracked
- data/memory/cognitive_traces.jsonl (~83M)
- data/cognitive_ledger/runtime_ledger.jsonl (~25M)
In .gitignore. They live on disk only. Backed up via scripts/backup_state.sh.

## After sync — verify state
  python -m interfaces.cli.digital_todd
Expected: Version 0.8, ~2454 cycles, 4 teachings, "you are the caretaker of bstm ecosystem"
If lower cycles → state was reset. Restore from ~/backups/todd-state/<latest>/

## After work
  git add -A && git commit -m "<what changed>" && git push origin main

## Never drop a stash without saving a patch
  git stash show -p stash@{0} > ~/tmp/dt-stash-full-$(date +%Y%m%d-%H%M%S).patch

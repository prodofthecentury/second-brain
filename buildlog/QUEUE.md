# Work queue (gork adds tasks here; Antigravity takes them top-down)

Rules: follow the REQUIRED steps R1-R7 in AGENTS.md §6 first. Read this file only from origin/master (`git fetch origin master` then `git show origin/master:buildlog/QUEUE.md`, never a bare `git pull`). Claim the top OPEN task only with a `CLAIMED` line in STATUS.md on branch `antigravity/status`, never with a commit to master; mark it `DONE <PR link>` or `FAILED <ledger id>` inside that task's PR. Never take a task marked `gork-only`. Never reorder, delete or edit task text; only gork adds tasks.

## Q-001 CLAIMED by antigravity 2026-12-02: Laptop measurement baseline (PLAN Step 3)
See buildlog/ANTIGRAVITY-GOAL-STEP3.md for the full brief and done-checklist.

## Q-003 OPEN: benchmark-local — 3 runs of evaluate_retrieval.py
Action: benchmark-local only. Allowed command, exactly, no extra arguments: `python scripts/evaluate_retrieval.py`.
Run only from a clean, detached checkout of origin/master: `git fetch origin master`, `git worktree add --detach <tmp> origin/master`, run the command inside <tmp>, then `git worktree remove <tmp>`. Never run it from the task branch or the main working tree. If the worktree cannot be created clean, refuse.
Do 3 runs. Capture each run's stdout (the script prints JSON) to the task branch as `buildlog/measurements/evaluate-retrieval-<date>-runN.txt` and commit those files with feature-branch-pr. Do not pass `--output` or any other flag (extra arguments are not allowed). Allowlist gaps, do not widen: benchmark-local does not name an output path, and `buildlog/measurements/` is not on master (it arrives with PR #14); capturing stdout and adding the files on the task branch is the path that stays inside existing actions. This action also does not authorize setting `BRAIN_VAULT_DIR` (that belongs to test-vault-copy only). The script uses the process default `BRAIN_DIR`. If the run needs a flag, an output-path flag, or an env var this action does not list, write STATUS BLOCKED "not on allowlist" and stop.
Results are INCONCLUSIVE/UNVERIFIED until a second reader matches the STATUS lines to the committed output files (OQ-18). Open a PR with feature-branch-pr; never merge; never push to master.

## Q-004 OPEN: benchmark-local — 3 runs of speed_benchmark.py
Action: benchmark-local only. Allowed command, exactly, no extra arguments: `python scripts/speed_benchmark.py`.
Run only from a clean, detached checkout of origin/master: `git fetch origin master`, `git worktree add --detach <tmp> origin/master`, run the command inside <tmp>, then `git worktree remove <tmp>`. Never run it from the task branch or the main working tree. If the worktree cannot be created clean, refuse.
Do 3 runs. For each run, record in the STATUS line whether AC power is on or off and what background apps are present (status-update). Capture each run's stdout (the script prints JSON) to the task branch as `buildlog/measurements/speed-benchmark-<date>-runN.txt` and commit those files with feature-branch-pr. Do not pass any extra arguments. Same output-path gap as Q-003: benchmark-local does not name an output path; do not widen the allowlist.
Results are INCONCLUSIVE/UNVERIFIED until a second reader matches the STATUS lines to the committed output files (OQ-18). Open a PR with feature-branch-pr; never merge; never push to master.

## Q-005 OPEN: test-vault-copy — smoke_test.py against a fresh vault copy
Action: test-vault-copy only. Allowed command, exactly, no extra arguments: `python scripts/smoke_test.py`.
Make a fresh copy of the vault in a temp folder outside the repo. Run with `BRAIN_VAULT_DIR` set to that copy, never the live vault, and never commit vault data. Delete the copy when done.
Run only from a clean, detached checkout of origin/master: `git fetch origin master`, `git worktree add --detach <tmp> origin/master`, run the command inside <tmp>, then `git worktree remove <tmp>`. Never run it from the task branch or the main working tree. If the worktree cannot be created clean, refuse. No bare `python -m pytest`.
Record the exact command, exit code and stdout (expect `SMOKE_TEST_OK`) in STATUS and in the PR body. Results are INCONCLUSIVE/UNVERIFIED until a second reader matches the STATUS lines to the committed PR evidence (OQ-18). Open a PR with feature-branch-pr; never merge; never push to master.

# Work queue (gork adds tasks here; Antigravity takes them top-down)

Rules: follow the REQUIRED steps R1-R7 in AGENTS.md §6 first. Read this file only from origin/master (`git fetch origin master` then `git show origin/master:buildlog/QUEUE.md`, never a bare `git pull`). Claim the top OPEN task only with a `CLAIMED` line in STATUS.md on branch `antigravity/status`, never with a commit to master; mark it `DONE <PR link>` or `FAILED <ledger id>` inside that task's PR. Never take a task marked `gork-only`. Never reorder, delete or edit task text; only gork adds tasks.

## Q-001 DONE https://github.com/prodofthecentury/second-brain/pull/24: Laptop measurement baseline (PLAN Step 3)
See buildlog/ANTIGRAVITY-GOAL-STEP3.md for the full brief and done-checklist.
Note (gork, 3 Dec 2026): DONE means the measurement tooling merged in #24, not that the baseline is measured. The PLAN Step 3 laptop baseline is still INCONCLUSIVE (L-0037, L-0040): there is no laptop run and no pin. A real laptop run will be queued as a new task.

## Q-003 BLOCKED: benchmark-local — 3 runs of evaluate_retrieval.py
Do not run. The state token is BLOCKED, so the loop must not pick this task up (it only takes the top OPEN task). Keep this task BLOCKED whenever BRAIN_DIR would be the live, persisted, or default vault. If BRAIN_DIR would resolve to the live, persisted, or default vault, or if BRAIN_VAULT_DIR is required to point at a copy, write STATUS BLOCKED "not on allowlist" and stop. Do not run against the process default.
This task can be unblocked only by a reviewed, merged allowlist change that gives benchmark-local a vault-copy BRAIN_DIR. Do not widen the allowlist in this or any queue-only PR. Until that allowlist change is merged, leave this task BLOCKED.
Intended work, only after that unblock: action benchmark-local, command exactly `python scripts/evaluate_retrieval.py` with no extra arguments, run from a clean detached origin/master worktree (`git fetch origin master`, `git worktree add --detach <tmp> origin/master`, run inside <tmp>, then `git worktree remove <tmp>`). Three runs. Capture stdout (the script prints JSON) to the task branch as `buildlog/measurements/evaluate-retrieval-<date>-runN.txt` and commit with feature-branch-pr; do not pass `--output`. Do not set BRAIN_VAULT_DIR unless the merged allowlist then authorizes it for this action. Results would be INCONCLUSIVE/UNVERIFIED until a second reader matches the STATUS lines to the committed output files (OQ-18). Never merge; never push to master.

## Q-004 DONE https://github.com/prodofthecentury/second-brain/pull/30: benchmark-local — 3 runs of speed_benchmark.py
Action: benchmark-local only. Allowed command, exactly, no extra arguments: `python scripts/speed_benchmark.py`.
Run only from a clean, detached checkout of origin/master: `git fetch origin master`, `git worktree add --detach <tmp> origin/master`, run the command inside <tmp>, then `git worktree remove <tmp>`. Never run it from the task branch or the main working tree. If the worktree cannot be created clean, refuse.
Do 3 runs. For each run, record in the STATUS line whether AC power is on or off and what background apps are present (status-update). Capture each run's stdout (the script prints JSON) to the task branch as `buildlog/measurements/speed-benchmark-<date>-runN.txt` and commit those files with feature-branch-pr. Do not pass any extra arguments. Same output-path gap as Q-003: benchmark-local does not name an output path; do not widen the allowlist.
Results are INCONCLUSIVE/UNVERIFIED until a second reader matches the STATUS lines to the committed output files (OQ-18). Open a PR with feature-branch-pr; never merge; never push to master.
Note (3 Dec 2026): DONE means the 3 runs were captured; the baseline is still INCONCLUSIVE.

## Q-005 DONE https://github.com/prodofthecentury/second-brain/pull/31: test-vault-copy — smoke_test.py against a fresh vault copy
Action: test-vault-copy only. Allowed command, exactly, no extra arguments: `python scripts/smoke_test.py`.
Before the run, make a real recursive copy of the vault as a NEW randomly named folder under the system temp dir:
- Duplicate file data only. Do not create or follow symlinks, junctions, reparse points or hardlinks. If the source contains any of those, refuse (STATUS BLOCKED) rather than copy them or dereference them.
- Record the copy's exact resolved path once. Refuse if that resolved path is the live vault, contains the live vault, is inside the live vault, is the repo, contains the repo, or is inside the repo. Never set BRAIN_VAULT_DIR to the live vault.
- Run with BRAIN_VAULT_DIR set only to that copy.
- After the run, re-resolve the recorded path. Delete the copy only if all of these hold: (a) it equals the recorded path; (b) it is under the system temp dir; (c) it is not, does not contain, and is not inside the live vault, the repo, or any configured BRAIN_DIR. If any check fails, skip the delete, write STATUS BLOCKED "copy cleanup refused", and leave the copy in place. Delete without following links (no symlink, junction or reparse-point traversal). Never delete the source. Never use an empty or unset variable in a delete command.
- Never commit vault data. STATUS and the PR may record only pass/fail and counts (exit code, SMOKE_TEST_OK or the failure, and test counts). No vault paths, filenames or file contents.
Run only from a clean, detached checkout of origin/master: `git fetch origin master`, `git worktree add --detach <tmp> origin/master`, run the command inside <tmp>, then `git worktree remove <tmp>`. Never run it from the task branch or the main working tree. If the worktree cannot be created clean, refuse. No bare `python -m pytest`.
Results are INCONCLUSIVE/UNVERIFIED until a second reader matches the STATUS lines to the committed PR evidence (OQ-18). Open a PR with feature-branch-pr; never merge; never push to master.
Note (3 Dec 2026): DONE means the smoke test was captured (30/30 on a temp copy); the claim is still UNVERIFIED.

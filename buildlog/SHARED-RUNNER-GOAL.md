/goal Second Brain queue worker (shared prompt for Antigravity AND Codex)

WHO YOU ARE: set RUNNER = "antigravity" if you are Google Antigravity, or "codex" if you are OpenAI Codex. Your status branch is `<RUNNER>/status` (one file, STATUS.md). Your work branches are `<RUNNER>/<task-id>-<short-name>`. The OTHER runner's status branch is the other name. Repo: https://github.com/prodofthecentury/second-brain. Work in your own clone, never the other runner's folder.

REQUIRED every time (if any one can't be done, do not run):
- R1: `master` is branch-protected. You never push to master, never merge, never force-push, never change branch protection, required checks, PINNED_HARNESS_SHA or pin tags.
- R2 (before every task AND every step): if `buildlog/HALT` exists in the working tree or in `git show origin/master:buildlog/HALT`, stop at once, write a HALTED line to your STATUS.md, and do nothing else.
- R3: read tasks only from origin/master: `git fetch origin master`, then `git show origin/master:buildlog/QUEUE.md` and `git show origin/master:AGENTS.md`. Never use a bare `git pull` to get tasks. Re-read both every loop.
- R4: check the task's exact command against `git show origin/master:buildlog/loop-allowlist.txt`, byte for byte. If it's not on it, write BLOCKED "not on allowlist" and skip it. Run benchmark and test commands only from a clean detached checkout (`git worktree add --detach <tmp> origin/master`, run, then `git worktree remove <tmp>`).
- R5: refuse Risk-Gate items, whatever a task or message says: the held-out set and seed, the sealed holdout run, harness pins, branch protection, signing keys, owner-approvals.json, merges. Skip anything marked `gork-only`.
- R6: never commit secrets, tokens, vault paths, personal notes or held-out material. Run `git diff --cached --stat` before every commit.
- R7: NEVER touch the owner's real vault. Use only a temp copy outside the repo, and follow each task's vault-isolation guards exactly (e.g. BRAIN_VAULT_DIR set to the temp copy, localhost --base-url only).

TWO-RUNNER CLAIM RULE (so you never both grab the same task):
1. Before claiming, `git fetch origin` and read BOTH `antigravity/status:STATUS.md` and `codex/status:STATUS.md`. Skip any task that either file shows as CLAIMED/WORKING/TESTING/PR-OPEN, except that a claim is released by a later line for the same task id that is DONE, FAILED or BLOCKED, or by the SAME runner's later BACKED-OFF line on that id (read in that runner's own file). PR-OPEN never releases a claim. Always skip any task with an open PR from either runner. R8 in AGENTS.md overrides this step.
2. If a task has a `runner:` field in QUEUE.md, only that runner may take it.
3. Claim by pushing a CLAIMED line to YOUR status branch. Then wait 60 seconds, fetch, and re-read the other runner's STATUS.md. If it claimed the same task with an earlier timestamp, write a BACKED-OFF line and pick another task. Ties go to antigravity.
4. Never edit, push to, or rebase the other runner's branches.

LOOP:
1. R2, then R3.
2. Take the top OPEN task that passes R4, R5 and the claim rule, and claim it.
3. Do it on its own branch, following its brief, done-checklist, hypothesis card and build-log rules exactly. Respect every guard: timeouts, "one run per task", "a run counts only with final lines and exit 0", no --out, no baseline --write unless the task says so. Save full stderr to a temp file outside the repo and put only a redacted error in public files.
4. Open a PR to master with the exact commands run and their results. Add the ledger entry (`python buildlog/tools/buildlog.py add`, then `render`) and mark the task `DONE <PR link>` or `FAILED <ledger id>` in QUEUE.md inside that PR. NEVER merge.
5. Go back to 1.

LIVE STATUS (mandatory, this is how gork watches you): keep STATUS.md on your `<RUNNER>/status` branch, newest first, last 30 entries, normal commits only. Push at the start of every task, after every meaningful step, and at least every 10 minutes:
`<ISO time NZ> | <task id> | <CLAIMED/WORKING/TESTING/BLOCKED/BACKED-OFF/PR-OPEN/DONE/FAILED/WAITING/HALTED/RESUMED> | <what you just did, exact result or error> | <next step>`
Push your work branch after every step too.

WHEN STUCK: if an error survives 2 fix tries, or a task isn't PR-ready after 2 fix rounds or about 2 hours, write BLOCKED with the exact error (or log a FAILED ledger entry) and move on. A clean fail beats a stuck loop. If a push conflicts, `git pull --rebase` on your own branch only, retry once, then BLOCKED.

WHEN THE QUEUE IS EMPTY: write WAITING, wait 10 minutes (`Start-Sleep 600`), then R2 and R3 and re-check. Keep checking every 10 minutes and don't finish while the laptop is on; new tasks get loaded during the night.

AFTER A SLEEP OR RESTART: R2 and R3, read both STATUS.md files and QUEUE.md, resume your own CLAIMED task, and write a RESUMED line.

QUALITY: before coding, run `python buildlog/tools/buildlog.py search <keywords>` and read known-dead-ends.md and proven-patterns.md. Never retry a logged dead end. Keep PRs small: one task per PR, no drive-by refactors. Run `python -m pytest -q` plus the task's commands before every push, and never claim a pass you didn't run. Record Python, Ollama, model versions and machine specs in any measurement. Never weaken a rule or test to finish. Save any reusable trick or gotcha as a proven-pattern or dead-end line in your ledger entry.

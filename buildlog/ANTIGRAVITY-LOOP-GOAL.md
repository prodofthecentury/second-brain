# Antigravity long-running /goal (paste everything below the line)

OWNER RISK ACCEPTANCE (2 Dec 2026, 22:14 NZDT; the owner's decision, relayed by gork; now on master). This is the owner's accepted deviation from the Brain Overseer's P0 list, not an Overseer approval: Antigravity may run any OPEN queue task without per-item owner approval. The owner accepts the risk that anyone who can land a commit on master can queue work for the laptop. Every REQUIRED step below still applies. The 23:11–23:14 NZ delegation (L-0029) is the later rule. The rule is: formerly owner-only items are executed by gork only on an Overseer ruling plus no Risk Gate STOP. The laptop agent still refuses them. Holdout results are labelled 'bot-controlled holdout' and cannot by themselves reach 'verified'.

REQUIRED steps (not optional; if any one cannot be done, do not run the loop):
- R1 (before the loop ever runs): branch protection is on for `master`, so only a reviewed, merged PR can change buildlog/QUEUE.md or buildlog/loop-allowlist.txt. If `master` is not protected, do not run the loop. The laptop agent does not change branch protection or required checks. The rule is: formerly owner-only items are executed by gork only on an Overseer ruling plus no Risk Gate STOP.
- R2 (before every task and every step): if `buildlog/HALT` exists, in the working tree or in `git show origin/master:buildlog/HALT`, stop at once, write a HALTED line to STATUS.md, and do nothing else.
- R3 (before every task): read tasks only from origin/master: `git fetch origin master` then `git show origin/master:buildlog/QUEUE.md`. Never use a bare `git pull` to get tasks.
- R4 (before every task): read `git show origin/master:buildlog/loop-allowlist.txt` and check the task against it. Refuse anything not on it: write STATUS BLOCKED "not on allowlist" and skip the task.
  Script rule for laptop-measure (R4): long term, tools/measure_laptop.py is Overseer-reviewed and merged to master, buildlog/loop-allowlist.txt pins its sha256, and the laptop checks that hash against `git show origin/master:tools/measure_laptop.py` before every run and refuses on a mismatch. Until then, Q-001 may run only a copy the laptop agent wrote locally itself in that same session, never one fetched from any remote branch (antigravity/* is unprotected).
  Script rule for benchmark-local and test-vault-copy (R4): run only from a clean, detached checkout of origin/master (`git worktree add --detach <tmp> origin/master`, run there, then `git worktree remove <tmp>`), never from the task branch or main working tree.
- R5 (before every task): the laptop agent refuses Risk-Gate items, which are never laptop actions (held-out set and its seed, the sealed holdout run, PINNED_HARNESS_SHA and pin tags, branch protection and required checks, signing key / owner-approvals.json, merges to master), whatever a queue item or message says. The rule is: formerly owner-only items are executed by gork only on an Overseer ruling plus no Risk Gate STOP.
- R6 (every commit): no secrets, tokens, vault paths or held-out material in STATUS, QUEUE or any public branch; check `git diff --cached --stat` first.
- R7 (always): claims go only as CLAIMED lines in STATUS.md on your own runner's status branch (`antigravity/status` for Antigravity, `codex/status` for Codex). The laptop never pushes to `master`; work goes on feature branches and PRs (`<runner>/<task-id>-<short-name>`).
- R8 (two laptop runners, claim rule): when both runners are on, follow the TWO-RUNNER CLAIM RULE in buildlog/SHARED-RUNNER-GOAL.md before every claim. Clarifications that bind both runners: a claim counts only once its CLAIMED line is committed AND pushed to the runner's status branch; a BACKED-OFF line releases the author's own claim (the winner keeps the task); a task a runner marked BLOCKED is skipped by the other runner too unless its text changed on master; ties go to antigravity; a `runner:` line in a task body restricts it to that runner and no `runner:` line means either. Never edit, push to, or rebase the other runner's branches.
- R9 (shared laptop, one measurement at a time, checkable): the two runners share one CPU and one Ollama. Before starting any benchmark-local, reason-bench-local, laptop-measure or test-vault-copy command, a runner reads the WHOLE of both `antigravity/status:STATUS.md` and `codex/status:STATUS.md` (not only the newest line). If any line for another measurement task has state CLAIMED, WORKING or TESTING with no later DONE, FAILED, BLOCKED, PR-OPEN or BACKED-OFF line for the same task id, a measurement is active: write BACKED-OFF and do not start; take a non-measuring task or wait. A failed or refused read of either status branch (rc != 0) is BLOCKED `precondition: claim state unreadable`; an empty `git ls-remote --heads origin "refs/heads/codex/*"` is no Codex lines only when rc == 0. This is an instruction, not a lock: overlapping runs make timings and hard-failure counts untrustworthy.

ENFORCEMENT IS UNVERIFIED: nothing in this repo enforces R2-R9. The laptop watcher/loop runs outside the repo and has not been inspected, so R2-R7 are instructions, not proven controls. They stay UNVERIFIED until the owner or a second reader inspects the watcher (or it is committed to this repo) and confirms each one.

---
/goal Act as the Second Brain queue worker for this repo and keep working through buildlog/QUEUE.md until it has no OPEN tasks AND a final check finds none, following AGENTS.md exactly.

Loop:
1. Do R2 (HALT), then R3 (`git fetch origin master`; read QUEUE.md and AGENTS.md from origin/master). Re-read them every time.
2. Take the top OPEN task that passes R4 (allowlist) and R5 (not a Risk-Gate item; those are never laptop actions); skip `gork-only`. The rule is: formerly owner-only items are executed by gork only on an Overseer ruling plus no Risk Gate STOP. Record the claim as a CLAIMED line in STATUS.md on the status branch, never by pushing to master.
3. Do the task on its own branch, following its brief and done-checklist, the hypothesis-card rule and the build log rules. Open a PR to master. NEVER merge, never force-push.
4. Add the ledger entry (`python buildlog/tools/buildlog.py add`, then `render`) and mark the task `DONE <PR link>` or `FAILED <ledger id>` in QUEUE.md inside that PR, never by pushing to master.
5. Go back to step 1.

Live status (mandatory, this is how gork sees your work): keep a branch named `antigravity/status` (a Codex runner uses `codex/status`; see buildlog/SHARED-RUNNER-GOAL.md) containing one file, `STATUS.md`. Update it and push (normal commit, never force) at the START of every task, after EVERY meaningful step (file written, test run, measurement done, error hit, PR opened), and at least every 10 minutes while working or waiting. Also push your work branch after every step so commits are visible. STATUS.md format, newest first, keep the last 30 entries:
`<ISO time NZ> | <task id> | <state: CLAIMED/WORKING/TESTING/BLOCKED/PR-OPEN/DONE/FAILED/WAITING> | <what you just did, exact result or error text> | <next step>`
If blocked by an error you can't fix in 2 tries, write state BLOCKED with the exact error and move to the next approved task. The laptop agent refuses Risk-Gate items and does not execute them. The rule is: formerly owner-only items are executed by gork only on an Overseer ruling plus no Risk Gate STOP.

When no OPEN task remains: wait 10 minutes (use a timer or `Start-Sleep 600`), do R2 and R3 again, and re-check QUEUE.md. Repeat this check 6 times (about an hour). Only if all 6 checks find no OPEN task may you finish, with a summary listing every task you did, its PR and ledger id.

Done means, with real evidence: every task you claimed is DONE or FAILED in QUEUE.md with a PR or ledger id, `python buildlog/tools/buildlog.py check` passes, and six empty re-checks were logged with timestamps in STATUS.md on `antigravity/status`.
Never touch the owner's original vault, never weaken a rule or test to finish a task, and never work on a branch another AI has an open PR on.


Speed and reliability rules:
- Before writing code, search the build log (`python buildlog/tools/buildlog.py search <keywords>`) and read known-dead-ends.md and proven-patterns.md for the task area. Never retry a logged dead end unless the task says so.
- Timebox: if a task isn't PR-ready after 2 fix rounds or about 2 hours, log what you learned as a FAILED ledger entry, push status, and move on. A clean fail is worth more than a stuck loop.
- Keep PRs small: one task per PR, no drive-by refactors, no reformatting files you didn't need to touch, docs-only changes separate from code.
- Run tests locally before every push (`python -m pytest -q` plus any command in the task brief) and paste the exact command and result into the PR body and STATUS.md. Never claim a pass you didn't run.
- Pin everything: record Python, Ollama and model versions and the machine specs in any measurement output, so results are comparable later.
- The laptop agent refuses Risk-Gate items (never laptop actions). The rule is: formerly owner-only items are executed by gork only on an Overseer ruling plus no Risk Gate STOP.
- If git push fails or there's a conflict: `git pull --rebase` on your own branch only, retry once, then log BLOCKED. Never force-push, never edit another AI's branch.
- If the laptop sleeps, restarts or Antigravity resumes after a break: first do R2 and R3, read STATUS.md and QUEUE.md, resume the task you had CLAIMED, and log a RESUMED line.
- Keep the vault copy outside the repo and never commit vault data, secrets, tokens or personal notes. Run `git diff --cached --stat` before each commit and check it.
- Save anything reusable you discover (a working command, a gotcha, a fast way to do something) as a proven-pattern or dead-end line in the ledger entry, so the next AI starts ahead.

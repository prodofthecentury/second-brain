# Antigravity long-running /goal (paste everything below the line)

OWNER RISK ACCEPTANCE (2 Dec 2026, 22:14 NZDT; the owner's decision, relayed by gork; it takes effect only if the owner merges this PR, and it is a deviation from the Brain Overseer's P0 list that the Overseer must accept): Antigravity may run any OPEN queue task without per-item owner approval. The owner accepts the risk that anyone who can land a commit on master can queue work for the laptop. Every other control below still applies, and owner-only items stay forbidden.

DO NOT PASTE OR RUN THIS LOOP until ALL of these P0 controls exist (see buildlog/playbooks/agent-without-connector.md).
1. No owner-only items: never take a task that touches the held-out set, the secret seed, PINNED_HARNESS_SHA, branch protection, the signing key / owner-approvals.json, or merges.
2. A fixed action allowlist; no open-ended briefs.
3. A HALT file, checked before each item and each step; if present, stop at once.
4. No secrets, tokens, vault paths or held-out material in STATUS, QUEUE or any public branch; the bus is not on a public unprotected branch.
5. The laptop never pushes to master.

---
/goal Act as the Second Brain queue worker for this repo and keep working through buildlog/QUEUE.md until it has no OPEN tasks AND a final check finds none, following AGENTS.md exactly.

Loop:
1. If the HALT file exists, stop now. `git pull`. Re-read AGENTS.md and buildlog/QUEUE.md every time.
2. Take the top OPEN task that uses only allowlisted actions (skip `gork-only`, skip anything owner-only). Record the claim as a CLAIMED line in STATUS.md on the status branch, never by pushing to master.
3. Do the task on its own branch, following its brief and done-checklist, the hypothesis-card rule and the build log rules. Open a PR to master. NEVER merge, never force-push.
4. Add the ledger entry (`python buildlog/tools/buildlog.py add`, then `render`) and mark the task `DONE <PR link>` or `FAILED <ledger id>` in QUEUE.md inside that PR, never by pushing to master.
5. Go back to step 1.

Live status (mandatory, this is how gork sees your work): keep a branch named `antigravity/status` containing one file, `STATUS.md`. Update it and push (normal commit, never force) at the START of every task, after EVERY meaningful step (file written, test run, measurement done, error hit, PR opened), and at least every 10 minutes while working or waiting. Also push your work branch after every step so commits are visible. STATUS.md format, newest first, keep the last 30 entries:
`<ISO time NZ> | <task id> | <state: CLAIMED/WORKING/TESTING/BLOCKED/PR-OPEN/DONE/FAILED/WAITING> | <what you just did, exact result or error text> | <next step>`
If blocked by an error you can't fix in 2 tries, write state BLOCKED with the exact error and move to the next approved task. Stop and wait for the owner on any owner-only or approval step.

When no OPEN task remains: wait 10 minutes (use a timer or `Start-Sleep 600`), `git pull` again, and re-check QUEUE.md. Repeat this check 6 times (about an hour). Only if all 6 checks find no OPEN task may you finish, with a summary listing every task you did, its PR and ledger id.

Done means, with real evidence: every task you claimed is DONE or FAILED in QUEUE.md with a PR or ledger id, `python buildlog/tools/buildlog.py check` passes, and six empty re-checks were logged with timestamps in STATUS.md on `antigravity/status`.
Never touch the owner's original vault, never weaken a rule or test to finish a task, and never work on a branch another AI has an open PR on.


Speed and reliability rules:
- Before writing code, search the build log (`python buildlog/tools/buildlog.py search <keywords>`) and read known-dead-ends.md and proven-patterns.md for the task area. Never retry a logged dead end unless the task says so.
- Timebox: if a task isn't PR-ready after 2 fix rounds or about 2 hours, log what you learned as a FAILED ledger entry, push status, and move on. A clean fail is worth more than a stuck loop.
- Keep PRs small: one task per PR, no drive-by refactors, no reformatting files you didn't need to touch, docs-only changes separate from code.
- Run tests locally before every push (`python -m pytest -q` plus any command in the task brief) and paste the exact command and result into the PR body and STATUS.md. Never claim a pass you didn't run.
- Pin everything: record Python, Ollama and model versions and the machine specs in any measurement output, so results are comparable later.
- Stop and wait for the owner on any owner-only or approval step.
- If git push fails or there's a conflict: `git pull --rebase` on your own branch only, retry once, then log BLOCKED. Never force-push, never edit another AI's branch.
- If the laptop sleeps, restarts or Antigravity resumes after a break: first `git pull`, read STATUS.md and QUEUE.md, resume the task you had CLAIMED, and log a RESUMED line.
- Keep the vault copy outside the repo and never commit vault data, secrets, tokens or personal notes. Run `git diff --cached --stat` before each commit and check it.
- Save anything reusable you discover (a working command, a gotcha, a fast way to do something) as a proven-pattern or dead-end line in the ledger entry, so the next AI starts ahead.

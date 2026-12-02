# Antigravity long-running /goal (paste everything below the line)

---
/goal Act as the Second Brain queue worker for this repo and keep working through buildlog/QUEUE.md until it has no OPEN tasks AND a final check finds none, following AGENTS.md exactly.

Loop:
1. `git pull` on master. Re-read AGENTS.md and buildlog/QUEUE.md every time (gork adds new tasks and rules there while you work).
2. Take the top task marked OPEN (skip `gork-only`). Commit the status change to `CLAIMED by antigravity <date>` and push before starting, so no other AI takes it.
3. Do the task on its own branch, following its brief and done-checklist, the hypothesis-card rule and the build log rules. Open a PR to master. NEVER merge, never force-push.
4. Add the ledger entry (`python buildlog/tools/buildlog.py add`, then `render`) and mark the task `DONE <PR link>` or `FAILED <ledger id>` in QUEUE.md.
5. Go back to step 1.

Live status (mandatory, this is how gork sees your work): keep a branch named `antigravity/status` containing one file, `STATUS.md`. Update it and push (normal commit, never force) at the START of every task, after EVERY meaningful step (file written, test run, measurement done, error hit, PR opened), and at least every 10 minutes while working or waiting. Also push your work branch after every step so commits are visible. STATUS.md format, newest first, keep the last 30 entries:
`<ISO time NZ> | <task id> | <state: CLAIMED/WORKING/TESTING/BLOCKED/PR-OPEN/DONE/FAILED/WAITING> | <what you just did, exact result or error text> | <next step>`
If blocked (error you can't fix in 2 tries, missing permission, owner input needed), write state BLOCKED with the exact error and keep going on the next OPEN task instead of stopping.

When no OPEN task remains: wait 10 minutes (use a timer or `Start-Sleep 600`), `git pull` again, and re-check QUEUE.md. Repeat this check 6 times (about an hour). Only if all 6 checks find no OPEN task may you finish, with a summary listing every task you did, its PR and ledger id.

Done means, with real evidence: every task you claimed is DONE or FAILED in QUEUE.md with a PR or ledger id, `python buildlog/tools/buildlog.py check` passes, and six empty re-checks were logged with timestamps in STATUS.md on `antigravity/status`.
Never touch the owner's original vault, never weaken a rule or test to finish a task, and never work on a branch another AI has an open PR on.


Speed and reliability rules:
- Before writing code, search the build log (`python buildlog/tools/buildlog.py search <keywords>`) and read known-dead-ends.md and proven-patterns.md for the task area. Never retry a logged dead end unless the task says so.
- Timebox: if a task isn't PR-ready after 2 fix rounds or about 2 hours, log what you learned as a FAILED ledger entry, push status, and move on. A clean fail is worth more than a stuck loop.
- Keep PRs small: one task per PR, no drive-by refactors, no reformatting files you didn't need to touch, docs-only changes separate from code.
- Run tests locally before every push (`python -m pytest -q` plus any command in the task brief) and paste the exact command and result into the PR body and STATUS.md. Never claim a pass you didn't run.
- Pin everything: record Python, Ollama and model versions and the machine specs in any measurement output, so results are comparable later.
- Never block on the owner. If owner input is needed, write the exact question into buildlog/open-questions.md, mark STATUS BLOCKED and take the next task.
- If git push fails or there's a conflict: `git pull --rebase` on your own branch only, retry once, then log BLOCKED. Never force-push, never edit another AI's branch.
- If the laptop sleeps, restarts or Antigravity resumes after a break: first `git pull`, read STATUS.md and QUEUE.md, resume the task you had CLAIMED, and log a RESUMED line.
- Keep the vault copy outside the repo and never commit vault data, secrets, tokens or personal notes. Run `git diff --cached --stat` before each commit and check it.
- Save anything reusable you discover (a working command, a gotcha, a fast way to do something) as a proven-pattern or dead-end line in the ledger entry, so the next AI starts ahead.

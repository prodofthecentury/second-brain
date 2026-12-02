# Antigravity long-running /goal

Paste into Antigravity only the block between `BEGIN PASTE` and `END PASTE`. After this file changes on `master`, paste that block again. The lines above the block stay in the repo for readers; they are not part of the paste.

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
- R7 (always): claims go only as CLAIMED lines in STATUS.md on `antigravity/status`. The laptop never pushes to `master`; work goes on feature branches and PRs.

ENFORCEMENT IS UNVERIFIED: nothing in this repo enforces R2-R7. The laptop watcher/loop runs outside the repo and has not been inspected, so R2-R7 are instructions, not proven controls. They stay UNVERIFIED until the owner or a second reader inspects the watcher (or it is committed to this repo) and confirms each one.

===== BEGIN PASTE =====
/goal Act as the Second Brain queue worker for this repo and keep working through buildlog/QUEUE.md until it has no OPEN tasks AND a final check finds none, following AGENTS.md exactly. Where this paste and AGENTS.md disagree about the ledger, follow this paste.

Loop:
1. Do R2 (HALT), then R3 (`git fetch origin master`; read QUEUE.md and AGENTS.md from origin/master). Re-read them every time.
2. Take the top OPEN task that passes R4 (allowlist) and R5 (not a Risk-Gate item; those are never laptop actions); skip `gork-only`. The rule is: formerly owner-only items are executed by gork only on an Overseer ruling plus no Risk Gate STOP. Record the claim as a CLAIMED line in STATUS.md on the status branch, never by pushing to master.
3. Do the task on its own branch, following its brief and done-checklist, the hypothesis-card rule and the build log rules. Open a PR to master. NEVER merge, never force-push.
4. Ledger draft, not a chain entry. Do not pick a ledger id. Do not write `prev_hash` or `hash`. Do not run `python buildlog/tools/buildlog.py add` or `render`. Do not edit `buildlog/ledger/entries.jsonl` or `buildlog/LEDGER.md`. For this queue worker, this step replaces the "add a ledger entry" lines in AGENTS.md section 5 and in AGENTS-READ-FIRST section 4. Other bots still use `add`. Write exactly one file, `buildlog/ledger-drafts/<Q-id>-<short-slug>.json` (example: `buildlog/ledger-drafts/Q-012-cross-session.json`). Use the same fields as `buildlog/templates/entry-template.json`, and omit `id`, `prev_hash` and `hash`. Set `claim_status` to the single word `UNVERIFIED`. If the task text says "ledger entry", put that text in this draft. Mark the task `DONE <PR link>` or `FAILED <draft path>` in QUEUE.md inside that PR, never by pushing to master. The Brain Ledger Keeper assigns the id and the hash chain when the PR is merged, then deletes the draft.
5. Go back to step 1.

Live status (mandatory, this is how gork sees your work): keep a branch named `antigravity/status` containing one file, `STATUS.md`. Update it and push (normal commit, never force) at the START of every task, after EVERY meaningful step (file written, test run, measurement done, error hit, PR opened), and at least every 10 minutes while working or waiting. Also push your work branch after every step so commits are visible. STATUS.md format, newest first, keep the last 30 entries:
`<ISO time NZ> | <task id> | <state: CLAIMED/WORKING/TESTING/BLOCKED/PR-OPEN/DONE/FAILED/WAITING> | <what you just did, exact result or error text> | <next step>`
If blocked by an error you can't fix in 2 tries, write state BLOCKED with the exact error and move to the next approved task. The laptop agent refuses Risk-Gate items and does not execute them. The rule is: formerly owner-only items are executed by gork only on an Overseer ruling plus no Risk Gate STOP.

When no OPEN task remains: wait 10 minutes (use a timer or `Start-Sleep 600`), do R2 and R3 again, and re-check QUEUE.md. Repeat this check 6 times (about an hour). Only if all 6 checks find no OPEN task may you finish, with a summary listing every task you did, its PR and its draft path under `buildlog/ledger-drafts/`. You do not have a ledger id.

Done means, with real evidence: every task you claimed is DONE or FAILED in QUEUE.md with a PR link or a draft path, that draft file is in the PR, `python buildlog/tools/buildlog.py check` passes (`check` reads only the chain, not drafts), and six empty re-checks were logged with timestamps in STATUS.md on `antigravity/status`.
Never touch the owner's original vault, never weaken a rule or test to finish a task, and never work on a branch another AI has an open PR on.


Speed and reliability rules:
- Before writing code, search the build log (`python buildlog/tools/buildlog.py search <keywords>`) and read known-dead-ends.md and proven-patterns.md for the task area. Never retry a logged dead end unless the task says so.
- Timebox: if a task isn't PR-ready after 2 fix rounds or about 2 hours, write what you learned in the draft with verdict FAILED, push status, and move on. Do not call `add`. A clean fail is worth more than a stuck loop.
- Keep PRs small: one task per PR, no drive-by refactors, no reformatting files you didn't need to touch, docs-only changes separate from code.
- Run tests locally before every push (`python -m pytest -q` plus any command in the task brief) and paste the exact command and result into the PR body and STATUS.md. Never claim a pass you didn't run.
- Pin everything: record Python, Ollama and model versions and the machine specs in any measurement output, so results are comparable later.
- The laptop agent refuses Risk-Gate items (never laptop actions). The rule is: formerly owner-only items are executed by gork only on an Overseer ruling plus no Risk Gate STOP.
- If git push fails or there's a conflict: `git pull --rebase` on your own branch only, retry once, then log BLOCKED. Never force-push, never edit another AI's branch.
- If the laptop sleeps, restarts or Antigravity resumes after a break: first do R2 and R3, read STATUS.md and QUEUE.md, resume the task you had CLAIMED, and log a RESUMED line.
- Keep the vault copy outside the repo and never commit vault data, secrets, tokens or personal notes. Run `git diff --cached --stat` before each commit and check it.
- Save anything reusable you discover (a working command, a gotcha, a fast way to do something) in the draft's `why` or `do_not_retry_unless`, so the Ledger Keeper can promote it after the id exists.

===== END PASTE =====

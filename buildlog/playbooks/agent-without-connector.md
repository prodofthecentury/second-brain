# Playbook: work with an agent that has no connector or API

Ledger: **L-0025** (INCONCLUSIVE: design worked, outcome PENDING, claim UNVERIFIED). Recorded 2 Dec 2026 (NZDT).

## Problem
An AI (Grok Bot) said it couldn't work autonomously with Antigravity, a local IDE agent on the owner's laptop that has no connector and no API.

## Dead ends
- **Live screen watching:** not possible; nothing can see the laptop screen.
- **A connector for Antigravity:** there isn't one.

## Solution
Use the shared git repo as the message bus. Everything is plain files and commits that any AI can read.
1. **Root `AGENTS.md`** that every AI reads first.
2. **`buildlog/QUEUE.md`**, a task queue. An agent CLAIMs the top OPEN task in a commit, then marks it DONE (PR link) or FAILED (ledger id).
3. **`buildlog/ANTIGRAVITY-LOOP-GOAL.md`**, a looping goal file the owner pastes into Antigravity once.
4. **Live status:** the local agent pushes one-line updates to `STATUS.md` on branch `antigravity/status` at the start of each task, after each step, and every 10 minutes.
5. **Watcher routine** (GitHub PR-opened listener plus a 20-minute cron) reads the status and wakes the coordinator AI (gork).
6. **The Overseer reviews the PRs and the owner merges.** Nobody else merges.

## Outcome
**PENDING, UNVERIFIED** until the first STATUS line is confirmed by someone other than the author (L-0025).
Observed when this entry was written: branch `antigravity/status` exists and held one line, `2026-12-02T21:53:54+13:00 | Q-001 | CLAIMED ...`. Only the Ledger Keeper has seen it; the watcher has not been inspected.

State of the referenced pieces on master at `076a50b`:
- Exist: `AGENTS.md`, `buildlog/QUEUE.md`, `buildlog/ANTIGRAVITY-LOOP-GOAL.md`, branch `antigravity/status` (STATUS.md).
- Not in the repo: the watcher routine (PR-opened listener and 20-minute cron). It is set up outside git, so this playbook can't show it.

## Related wins (same session, UNVERIFIED; no ledger entry or log yet)
- Cloud agent tokens can't re-run GitHub Actions (HTTP 403). Re-run from the owner's signed-in browser session instead.
- A base64 tarball sent to a cloud agent arrived corrupted. Plain text with a sha256 list worked.

## Don'ts
- Don't claim something is impossible before checking for a shared surface (repo, files, queue).
- Keep the cadence low to save credits (10-minute status, 20-minute watcher; don't poll faster).

## History
| Date (NZDT) | Event |
|---|---|
| 2 Dec 2026 | Grok Bot said autonomous work with Antigravity wasn't possible. |
| 2 Dec 2026 | Repo-bus design chosen; AGENTS.md, QUEUE.md and the loop goal file written. |
| 2 Dec 2026, 21:53 | First line seen on `antigravity/status` (Q-001 CLAIMED), observed by the Ledger Keeper only. |
| 2 Dec 2026 | Playbook and L-0025 written. Outcome still PENDING. |

Update this playbook with a new ledger entry (use `supersedes`) once the loop is confirmed or fails; don't edit L-0025.

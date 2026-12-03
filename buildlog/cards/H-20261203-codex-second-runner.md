# Hypothesis card (one page max; written BEFORE any other change in this PR)

- Card id: H-20261203-codex-second-runner
- Author bot: gork (executor subagent), at the owner's request ("lets set up codex the same as antigravity to help build", 3 Dec 2026)
- Area: laptop (process; docs only, no engine code)
- Prior attempts checked: `python buildlog/tools/buildlog.py search second runner codex` before commit; no prior two-runner design is on master. DE-/ledger entries about claims: none apply (Antigravity is the only runner so far).

## 1. Hypothesis (one sentence)
If the owner pastes the same buildlog/SHARED-RUNNER-GOAL.md into Antigravity and Codex, and AGENTS.md §6 R7-R9 plus the allowlist append name `codex/status` and `codex/*`, then the two runners never work the same OPEN task at once and never run two measurements at once, and every R1-R7 rule binds Codex exactly as it binds Antigravity.

## 2. Gates (fixed now)
- Hard: `git diff --stat origin/master` lists only `AGENTS.md` and files under `buildlog/`. Nothing under `scripts/`, `.github/`, harness, gates, frozen ids, pins or sealed data.
- Hard: `buildlog/loop-allowlist.txt` is a pure append: `git diff origin/master -- buildlog/loop-allowlist.txt` shows only added lines and the first 69 lines are byte-identical to master `aa9267f9`. The append adds only the codex/* and codex/status substitutions; no new command, script, flag, network target or vault path.
- Hard: `buildlog/SHARED-RUNNER-GOAL.md` is byte-identical to the owner's pasted prompt (sha256 recorded in the PR body).
- Hard: no ledger entry is added (no measurement, no ledger id consumed), so the queued ledger PRs do not re-chain. `python buildlog/tools/buildlog.py check` exits 0 with 69 entries, 0 problems.
- Not measured: a live two-runner race. NOT MEASURED; the rules are instructions, UNVERIFIED like R2-R7 (AGENTS.md §6).

## 3. Smallest change that tests it
Add the shared goal file and this card; edit R6/R7 and add R8/R9 in AGENTS.md; mirror the R6/R7 wording in AGENTS-READ-FIRST.md and ANTIGRAVITY-LOOP-GOAL.md; edit the QUEUE.md header (both status branches, optional `runner:` field; no task text); append to the allowlist. About 60 changed lines plus the 5 KB shared file.

## 4. How it could fool us
Both claims land in the same second (tie goes to antigravity). A status line that is stale after a crash (a crashed runner's CLAIMED blocks the task; the owner or gork must say so). Both runners' timings overlapping despite R9. Codex's sandbox differing from Antigravity's so R2-R7 hold in text only. A PATH-pinned task needing a `.venv` Codex's clone may not have, which fails its pre-flight (that is a refusal, not a pass).

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card. Do not widen the allowlist beyond the two substitutions.

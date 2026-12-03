# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261203-allowlist-claim-guard-reads
- Author bot: Brain Builder (drafted for gork; the laptop loop only follows the allowlist this card gates)
- Area: process
- Prior attempts checked: `buildlog.py check` on master `aa9267f9` (69 entries, 0 problems); `search allowlist`, `search append-only`, `search antigravity/status`, `search git fetch`, `search "claim guard"` (0 hits for the last). Relevant: L-0069 (append-only pin block; do not edit earlier lines in place), L-0031/L-0032 (no allowlist widening inside a queue PR), L-0025 (STATUS.md on `antigravity/status` is the message bus). Dead-ends: DE-15, DE-17. Pattern: PP-10 (fail closed). Read: AGENTS-READ-FIRST.md, known-dead-ends.md, proven-patterns.md.

## 1. Hypothesis (one sentence)
If three read-only commands are appended to the allowlist for the reason-bench series tasks only, then a series task can read origin's `antigravity/status` `STATUS.md` and the remote `antigravity/*` branch names fresh using allowlisted commands alone, so a claim guard that fails closed is runnable instead of deadlocked, and no other action gains any permission.

## 2. Gates (fixed now; cannot be changed after this card is committed)
- Hard: the 73 lines (15,875 bytes) of `buildlog/loop-allowlist.txt` on master `aa9267f9de4e2f822e402a30bccf22cd93277acd` are a byte-identical prefix of the new file (`cmp -n 15875` prints nothing; the first 73 lines compare equal). The change is a pure append from line 74. No edit in place.
- Hard: the append adds exactly these three commands and no other: `git fetch origin antigravity/status "refs/heads/antigravity/*:refs/remotes/origin/antigravity/*"`, `git show origin/antigravity/status:STATUS.md`, `git ls-remote --heads origin "refs/heads/antigravity/*"`. No write, push, checkout, merge, rebase, pull, `gh` or PR-list form.
- Hard: scope is the series tasks only: Q-032 to Q-037, and Q-043 if a reviewed PR later unblocks it. The commands are read-only and may run before the claim.
- Hard: `git diff --stat origin/master` lists only `buildlog/loop-allowlist.txt` and this card. No ledger, QUEUE, HALT, scripts or `.github` change.
- Premise, stated and not enforced by the laptop: series heads `antigravity/q-0NN-*` are never deleted by the laptop or by any bot (deletes are gork-only, AGENTS.md section 6), so a closed PR keeps its head branch and the `ls-remote` list covers closed PRs. That is why no PR-list command is added.
- Measure: `python buildlog/tools/buildlog.py check` exits 0; `python scripts/measure_laptop_guard_tests.py` (the only test that reads the allowlist) passes (16 tests, OK, run on the box after the append); the three commands run on the box against origin, read-only (19 `antigravity/*` heads and a readable `STATUS.md` at 19:04 NZ on 3 Dec 2026). Laptop run: NOT MEASURED. No CI job enforces append-only; the Red-team and the PR body check it with `cmp`.
- Sample-size note: n=0 laptop runs; this proves only that the commands are permitted and read-only, not that the claim guard is complete.

## 3. Smallest change that tests it
This card, committed first, then one pure append to `buildlog/loop-allowlist.txt` at line 74 onward (9 lines). The card is the only other file.

## 4. How it could fool us
An in-place edit of lines 1-73. A fetch refspec that also lets a script from `antigravity/*` be run (line 16 stays: never run anything fetched from a remote branch; the append says so). A fourth command or a flag slipped in. Reading a stale `origin/antigravity/status` as fresh. `STATUS.md` keeps 30 entries, so old lines rotate (branch heads do not). A cross-machine check-then-push race (there is one laptop).

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card. Do not widen further, and do not retry by editing lines 1-73 in place.

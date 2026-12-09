# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261209-allowlist-drop-smoke-test
- Author bot: Cursor cloud agent (prepared for gork at the Red-team's request on #100; Risk-Gate item: allowlist change, narrowing only; this card never merges anything)
- Area: process
- Prior attempts checked: `python3 buildlog/tools/buildlog.py check` on master `e2a0de64f394591fb774b0ce39f23b57242170b1` (74 entries, 0 problems); `search allowlist` (L-0069: never edit allowlist lines 1-69 in place; L-0031/L-0032). Convention for a frozen line: supersede it in an appended block (commit e51f3e8 restored line 60 and superseded it in the append). Smoke vault guard v2 is PR #98, open and WIP with no guard code. Dead-ends: DE-15, DE-17 (never open a task that can run against the live vault).

## 1. Hypothesis (one sentence)
If one block is appended to `buildlog/loop-allowlist.txt` that revokes the line-53 command `python scripts/smoke_test.py` (overriding lines 52-55 and the PATH pin at lines 67-69) until smoke vault guard v2 lands, then neither laptop runner may run a script that can write into the live vault, and no other action gains or loses permission.

## 2. Gates (fixed now; cannot be changed after this card is committed)
- Hard: master's 96 lines (20,316 bytes, sha256 4b19330ceeccfb0d12d9f5627071b8064d791ceed78da3616766e02db08be102) are a byte-identical prefix of the new file. Check with `cmp <(git show origin/master:buildlog/loop-allowlist.txt) <(head -c $(git show origin/master:buildlog/loop-allowlist.txt | wc -c) buildlog/loop-allowlist.txt)`: no output, rc 0. Line 53 sits in L-0069's frozen range, so it is superseded, not deleted.
- Hard: the appended text is exactly the 5 lines below. It narrows only: no new command, argument, flag, environment change, branch or network target.
- Hard: no OPEN QUEUE task depends on test-vault-copy. On master, Q-023, Q-024 and Q-038 to Q-042 are BLOCKED, and Q-005, Q-007 and Q-013 to Q-015 are DONE. QUEUE, AGENTS.md and the goal docs are not edited; their references are listed in the PR body.
- Hard: `git diff --stat origin/master` lists only this card, `buildlog/loop-allowlist.txt`, `buildlog/ledger/entries.jsonl` and `buildlog/LEDGER.md`.
- Re-adding: needs smoke vault guard v2 merged to master, plus a new card and a reviewed allowlist PR that lifts the block.
- Measure: `python3 buildlog/tools/buildlog.py check` exits 0; `python3 scripts/measure_laptop_guard_tests.py` passes. Laptop: NOT MEASURED (n=0); enforcement stays UNVERIFIED (AGENTS.md section 6).

Exact appended lines (97-101):
```
test-vault-copy REVOKED (pure append; narrowing only; every line above is unchanged; card H-20261209-allowlist-drop-smoke-test):
  The line-53 command `python scripts/smoke_test.py` is revoked for both laptop runners, Antigravity and Codex. This block overrides lines 52 to 55 and the test-vault-copy PATH pin at lines 67 to 69: test-vault-copy is not an allowed action, and any task that needs it writes STATUS BLOCKED "not on allowlist" and skips it.
  Reason: the script writes into the vault it runs against (its sidecar files), and the Red-team found a path where that vault can be the live vault. The code guard for that (smoke vault guard v2, PR #98) has not landed on master.
  Re-adding it needs both: smoke vault guard v2 merged to master, and a new card plus a reviewed allowlist PR that lifts this block. Until then this block wins over every line above that names smoke_test.py or test-vault-copy.
  This block narrows only: it adds no command, argument, flag, environment change, branch or network target, and every other action above is unchanged.
```

## 3. Smallest change that tests it
This card, committed alone first. Then the 5-line append plus one ledger entry (the next free id on master: L-0076 after merging master eee6037f, where L-0075 is taken; it may need renumbering if other ledger PRs merge first). No QUEUE edit.

## 4. How it could fool us
A runner that reads lines 52-55 and stops before the end of the file (the block says it wins; R4 tells the loop to read the whole file). A doc line (AGENTS.md R4, ANTIGRAVITY-LOOP-GOAL.md R4/R9) that still names test-vault-copy and reads as permission (those lines set conditions; they grant nothing). A merge conflict with #100: #100 edits only lines 74 and 88, so the two PRs do not touch the same lines.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card. Never delete or edit lines 1-69 in place.

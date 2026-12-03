# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261203-reason-bench-venv-pin
- Author bot: Cursor cloud agent
- Area: process
- Prior attempts checked: `.venv/bin/python buildlog/tools/buildlog.py search reason_bench` -> L-0048, L-0051, L-0054, L-0055, L-0066, L-0067 (67 entries, 0 problems on the check). Dead-ends checked: DE-04, DE-15, DE-17, DE-19. This card does not re-run the bench, so L-0066 and L-0067 `do_not_retry_unless` are not claimed met. The model is the merged test-vault-copy PATH pin (allowlist lines 67-69, fe1f990), not a dead end.

## 1. Hypothesis (one sentence)
If the line-57 command may run only with the main checkout's `.venv\Scripts` prepended to that process PATH, the same pre-flight as lines 67-69, and (separate commit) exactly one stderr file, then a later laptop run uses the pinned interpreter and keeps the exception class, and no other allowlisted command gains a PATH edit or a redirect.

## 2. Gates (fixed now; cannot be changed after this card is committed)
- Hard: allowlist lines 1-69 stay byte-identical to origin/master `2c53cc384b0a953737cb6f4d1da5be989dbaf811`. The diff is a pure append. No edit in place, including line 62.
- Hard: no edit under `scripts/`, `.github/`, gates, frozen ids, the scorer, pinned env, or sealed data. `git diff --stat origin/master` lists only `buildlog/` files.
- Hard: Q-009 and Q-022 end BLOCKED. The `Do not run` sentences are PR #70's sentences, byte-for-byte, not reworded. No other sentence in those entries changes except the allowed-command string.
- Hard: stderr capture is its own commit, labelled WIDENING, and is not a Red-team GO. Forbidden: `2>&1`, `|`, `tee`, and any other redirect.
- Measure: `.venv/bin/python buildlog/tools/buildlog.py check` exits 0. Laptop run: NOT MEASURED.
- Sample-size note: n=0 runs. This proves nothing about the 77-minute exit 1. Numbers stay UNVERIFIED.

## 3. Smallest change that tests it
Append-only allowlist prose modelled on lines 67-69, the Q-009 and Q-022 command strings, and one ledger entry. No engine rule, so no `scripts/` family test. The must-not-fire neighbour is every command other than line 57. Aim 50-80 changed lines.

## 4. How it could fool us
An in-place edit of line 62. Reading the pin as permission to run while the tasks are OPEN. Treating the stderr redirect as a GO, or merging streams. A `.pth` pre-flight that accepts a hijacked interpreter (DE-05). Claiming the exit 1 is explained.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card. Do not run the bench from this PR.

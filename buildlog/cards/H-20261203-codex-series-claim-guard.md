# Hypothesis card (one page max; written for the #81 fix round, after #79 merged)

- Card id: H-20261203-codex-series-claim-guard
- Author bot: gork (executor), at the Overseer's ruling on #81 after #79 merged
- Area: laptop (process; docs only)
- Prior attempts checked: this extends, and does not edit, `H-20261203-reason-bench-repeat-series-v4.md` (byte-identical to origin/master `2d26f6cd`, sha256 `f903b566a63b7bfd9f21edbfc53e60ca10744c6ea59ecb6ba10d7728e501002e`) and `H-20261203-allowlist-claim-guard-reads.md`. No new `buildlog.py search` hits require a different design. Dead-end to avoid: editing a frozen card mid-series (as with #66/#67).

## 1. Hypothesis (one sentence)
If the Q-032 to Q-037 claim guard also reads `codex/status:STATUS.md` and `codex/*` heads, with the same fail-closed rules as the v4 card, then Antigravity and Codex cannot both run the same series task.

## 2. Gates (fixed now)
- Hard: the v4 card is byte-identical to origin/master `2d26f6cd`.
- Hard: `buildlog/loop-allowlist.txt` is a pure append. The first 87 lines (master's 82, then the existing #81 Codex runner block) are a byte-identical prefix. The append adds exactly these three commands and no other: `git fetch origin codex/status "refs/heads/codex/*:refs/remotes/origin/codex/*"`, `git show origin/codex/status:STATUS.md`, `git ls-remote --heads origin "refs/heads/codex/*"`. Either laptop runner may run them, same scope as the series-claim-reads block. No write, push, checkout, merge, rebase, pull, `gh` or PR-list form.
- Hard: QUEUE.md edits are only the claim-guard sentences on Q-032 to Q-037 and the precondition sentences on Q-033 to Q-037. No `runner: antigravity` exclusion. No other task text.
- Hard: `git diff --stat` against the merge commit lists only this card, `buildlog/QUEUE.md` and `buildlog/loop-allowlist.txt`. No ledger, HALT, scripts, `.github` or harness change. `python buildlog/tools/buildlog.py check` exits 0 with 0 problems.
- Missing `codex/*` refs: if `git ls-remote --heads origin "refs/heads/codex/*"` succeeds and lists none, that is no Codex claims, not `claim state unreadable`. If any `codex/*` ref exists and fetch or show then fails, stay fail-closed.
- Not measured: a live two-runner race. UNVERIFIED.

## 3. Smallest change that tests it
This card, one allowlist append, and the QUEUE guard and precondition wording. Aim under 40 changed lines besides this card.

## 4. How it could fool us
Editing the v4 card or lines 1-87 of the allowlist in place. Treating a missing `codex/status` branch as unreadable and blocking the series. Checking only one STATUS file, or only `antigravity/*` heads.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card. Do not retry by editing earlier allowlist lines or the v4 card in place.

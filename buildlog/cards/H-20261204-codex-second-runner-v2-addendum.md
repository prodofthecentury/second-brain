# Hypothesis card (one page max; committed BEFORE the wording it gates; does not edit H-20261204-codex-second-runner-v2)

- Card id: H-20261204-codex-second-runner-v2-addendum
- Author bot: gork (executor), fix on #82 after Red-team GO-WITH-CHANGES on dca46443 (`riskgate-82-dca46443.md`)
- Area: laptop (process; docs only)
- Supersedes: nothing. This addendum extends, and does not edit, `H-20261204-codex-second-runner-v2.md` (commit 8e053c30), which stays byte-identical.
- Prior attempts checked: the v2 card already closed the ls-remote rc gap, the Q-043 guard and the R9 whole-file scan in AGENTS.md and the QUEUE guards. Residual named by the Red-team: SHARED-RUNNER-GOAL.md claim-rule step 1 omitted BACKED-OFF as a release, and ANTIGRAVITY-LOOP-GOAL.md R9 was still newest-line-only.

## 1. Hypothesis (one sentence)
If SHARED-RUNNER-GOAL.md claim-rule step 1 treats a later same-id BACKED-OFF or PR-OPEN line as a release of a CLAIMED (or WORKING or TESTING) entry, alongside DONE, FAILED and BLOCKED, and if ANTIGRAVITY-LOOP-GOAL.md R9 is the same whole-file scan as AGENTS.md, then a BACKED-OFF claim cannot block the other runner forever and no runner following LOOP-GOAL will start a measurement from the newest STATUS line only.

## 2. Gates (fixed now)
- Hard: this card is the only change in its commit. The next commit is the wording. `H-20261204-codex-second-runner-v2.md` is byte-identical to 8e053c30. No existing card is edited.
- Hard: SHARED-RUNNER-GOAL.md step 1, and the owner's paste copy `/workspace/runner-prompt/SHARED-RUNNER-GOAL.md`, stay byte-identical to each other. A later same-id BACKED-OFF or PR-OPEN line releases a CLAIMED/WORKING/TESTING entry, matching AGENTS.md R8 and R9, alongside DONE, FAILED and BLOCKED. The "open PR from either runner" skip is unchanged.
- Hard: ANTIGRAVITY-LOOP-GOAL.md R9 is the same whole-file scan as AGENTS.md R9 (not only the newest line; same start and end states, including PR-OPEN and BACKED-OFF; same rc != 0 rule).
- Hard: `git diff --stat` against dca46443 lists only this card, SHARED-RUNNER-GOAL.md and ANTIGRAVITY-LOOP-GOAL.md. The allowlist is unchanged and remains a pure append versus origin/master (82-line prefix). No scripts, `.github`, harness, ledger or HALT change. `python buildlog/tools/buildlog.py check` exits 0 with 0 problems.
- Not measured: a live BACKED-OFF then re-claim, or a two-runner measurement race. UNVERIFIED.

## 3. Smallest change that tests it
This card, then two wording edits in the next commit. No allowlist or QUEUE change.

## 4. How it could fool us
Editing the v2 card in place. Changing only the repo copy of the shared prompt, so the owner pastes the old rule. Leaving LOOP-GOAL R9 as newest-line-only, so a runner that follows that file ignores the AGENTS.md scan.

## 5. Kill condition
After 2 fix rounds that still fail a gate, stop. Log FAILED and write a new card. Do not edit earlier cards or allowlist lines 1 to 82 in place.

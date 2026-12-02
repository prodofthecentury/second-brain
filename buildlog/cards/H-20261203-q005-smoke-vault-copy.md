# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261203-q005-smoke-vault-copy
- Author bot: Antigravity (queue worker, Q-005)
- Area: laptop
- Prior attempts checked: `python buildlog/tools/buildlog.py search Q-005` and `search smoke_test` -> L-0031, L-0032 (Overseer approved Q-005 link-free recursive copy + resolved-path guards + pass/fail/counts-only reporting), L-0040 (resolve both sides via `realpath` before comparing). Dead-ends checked: DE-15, DE-17, DE-18.

## 1. Hypothesis (one sentence)
If we duplicate regular file bytes of the active vault into a fresh randomly named system-temp folder (refusing on any symlink, junction, reparse point, or hardlink and reporting `realpath` separation on both sides) and run `python scripts/smoke_test.py` inside a clean detached checkout of `origin/master` with `BRAIN_VAULT_DIR` set only to that copy, then all `28` smoke checks pass (`SMOKE_TEST_OK`, exit `0`) and the temp copy is safely verified and deleted without touching the live vault.

## 2. Gates (fixed now, copied from QUEUE.md Q-005 and loop-allowlist.txt; cannot be changed after code starts)
- Hard gates:
  - Link-free copy (`Q-005`): inspect every source directory/entry via `lstat`; refuse (`STATUS BLOCKED`) if any symlink, junction, reparse point, or hardlink (`st_nlink > 1`) exists; copy regular file bytes only into a new randomly named system-temp folder.
  - Resolved-path separation (`Q-005`, `DE-18`): resolve both the destination and all live/configured vault and repo roots via `os.path.realpath`; refuse if destination equals, contains, or sits inside any live/configured vault or repo.
  - Detached clean checkout (`R4`): run exact command `python scripts/smoke_test.py` with zero extra arguments inside a clean detached `origin/master` worktree with `BRAIN_VAULT_DIR` set only to the copy; no bare `python -m pytest`.
  - Safe link-free cleanup (`Q-005`): re-resolve after the run and delete without following links only if all checks (a)-(c) pass; otherwise skip delete and log `STATUS BLOCKED "copy cleanup refused"`.
  - Redaction (`Q-005`, `R6`): record only pass/fail and test counts (`exit_code`, `SMOKE_TEST_OK`, and test counts) in `STATUS.md` and the PR — zero vault paths, filenames, or file contents; results stay `INCONCLUSIVE` / `UNVERIFIED` until `OQ-18` verification.
- Measure: `python scripts/smoke_test.py` inside clean detached `origin/master` (`ef54a666571d...`) with `BRAIN_VAULT_DIR` pointing at the isolated temp copy (`dataset_hash: NONE` — no vault hashes/paths/filenames recorded per Q-005).
- Sample-size note (`H5`): `1` smoke-test run (`28` deterministic checks in `smoke_test.py`) verifies functional invariants on `ef54a66` (`0/28` check failures bounds check-level error below ~`10.7%` by `3/28`) and remains `UNVERIFIED` until `OQ-18` review.

## 3. Smallest change that tests it
Add this card, one counts-only summary record `buildlog/measurements/smoke-test-2026-12-03.txt` (containing only `exit_code`, `SMOKE_TEST_OK` status, test count, commit sha, and machine/runtime versions — zero paths or filenames), one ledger entry + `LEDGER.md`, and mark `Q-005 DONE <PR>` in `buildlog/QUEUE.md` (<100 lines total, zero code edits).

## 4. How it could fool us
- Comparing unresolved paths when a junction or symlink sits above the live vault (`DE-18`; prevented by resolving both sides with `os.path.realpath`).
- Recording raw stdout lines that include even synthetic filenames (`smoke_test.py` prints a synthetic filename before `SMOKE_TEST_OK`; prevented by recording only exit code, `SMOKE_TEST_OK` pass/fail token, and test counts).

## 5. Kill condition
Refuse immediately (`STATUS BLOCKED`) if any link/hardlink or path-overlap check fails; after 2 fix rounds on any other error, stop and log FAILED.

3 Dec 2026: base sha typo corrected to ef54a666571d; the test count was pre-estimated at 28, and the run found 30.

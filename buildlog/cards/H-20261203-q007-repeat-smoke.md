# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261203-q007-repeat-smoke
- Author bot: Antigravity (queue worker, Q-007)
- Area: laptop
- Prior attempts checked: `python buildlog/tools/buildlog.py search smoke_test` -> L-0031, L-0032, L-0053 (PR #31 single-run `SMOKE_TEST_OK`, `30/30` passed, `INCONCLUSIVE`/`UNVERIFIED`; Q-007 requests 3 repeat runs on fresh vault copies). Dead-ends checked: DE-15, DE-17, DE-18.

## 1. Hypothesis (one sentence)
If we run `python scripts/smoke_test.py` with no extra arguments 3 separate times inside fresh clean detached checkouts of `origin/master` (short sha `ebc0902`), each against a newly created link-free randomly named system-temp vault copy verified via `realpath` on both sides and deleted link-free before the next run, then all 3 runs exit `0` with `SMOKE_TEST_OK` (`30/30` tests passed) and `DELETED_VERIFIED` cleanup without touching the live vault.

## 2. Gates (fixed now, copied from QUEUE.md Q-007 and loop-allowlist.txt; cannot be changed after code starts)
- Hard gates:
  - Fresh link-free copy per run (`Q-007`): for each of Runs 1..3, scan source entries without following links (`FILE_FLAG_OPEN_REPARSE_POINT` + `NumberOfLinks`), refuse (`STATUS BLOCKED`) on any symlink, junction, reparse point, or hardlink, duplicate regular file bytes into a new randomly named system-temp folder, and clean it up before the next run.
  - Resolved-path separation (`Q-007`, `DE-18`): resolve both the temp copy and all live/configured vault and repo roots via `GetFinalPathNameByHandleW` (`realpath`); refuse if destination equals, contains, or sits inside any live/configured vault or repo.
  - Detached clean checkout & allowlist hygiene (`R4`, `Q-007`): run exact command `python scripts/smoke_test.py` (zero extra arguments) inside a clean detached `origin/master` worktree with `BRAIN_VAULT_DIR` set only to that run's copy; do not run `python -m pytest`, `sha256sum`, `certutil`, or `Get-FileHash`.
  - Safe link-free cleanup (`Q-007`): after each run, re-resolve the recorded path, verify checks (a)-(c), and delete bottom-up without following links; skip delete and log `STATUS BLOCKED "copy cleanup refused"` on any check failure.
  - Redaction & `OQ-18` (`Q-007`, `R6`): record only pass/fail and counts (`exit_code`, `SMOKE_TEST_OK` or failure, pass/test counts, and `copy_cleanup`) per run in `STATUS.md` and in `buildlog/measurements/smoke-test-repeat-2026-12-03.txt` — zero vault paths, filenames, or file contents; results stay `INCONCLUSIVE` / `UNVERIFIED` until `OQ-18` matching.
- Measure: `python scripts/smoke_test.py` (`3` runs on fresh detached `origin/master` checkouts at short sha `ebc0902`; `dataset_hash: NONE` per Q-007 redaction rule).
- Sample-size note (`H5`): `n=3` runs (`30` deterministic smoke checks per run = `90` check executions) verify repeatability across fresh temp copies (`0/3` run failures cannot bound rare run-level failures tightly by `3/3`, and `0/30` distinct checks bounds check-level error below ~`10%`).

## 3. Smallest change that tests it
Add this card, one counts-only summary `buildlog/measurements/smoke-test-repeat-2026-12-03.txt`, one ledger entry + `LEDGER.md`, and mark `Q-007 DONE <PR>` in `buildlog/QUEUE.md` (<110 lines total, zero code or allowlist edits).

## 4. How it could fool us
- Reusing one vault copy across the 3 runs instead of creating and deleting a fresh copy per run (prevented by verifying deletion before starting the next run).
- Running unlisted hash tools (`Get-FileHash`/`sha256sum`/`certutil`) or leaking filenames/paths from raw stdout (prevented by omitting hash commands and recording counts/tokens only).

## 5. Kill condition
Refuse immediately (`STATUS BLOCKED`) if any link/hardlink, path-overlap, or cleanup guard fails; after 2 fix rounds on any other error, stop and log FAILED.

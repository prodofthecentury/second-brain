# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261203-q013-smoke-flake
- Author bot: Antigravity (queue worker, Q-013)
- Area: laptop
- Prior attempts checked: `python buildlog/tools/buildlog.py search smoke_test` -> L-0031, L-0032, L-0053, L-0057 (`do_not_retry_unless` addressed because `Q-013` was explicitly merged to `origin/master:buildlog/QUEUE.md` as an independent `n=80` flake-rate bound rather than a repeat of Q-005 or Q-007). Dead-ends checked: DE-14, DE-15, DE-17, DE-18.

## 1. Hypothesis (one sentence)
Across `80` runs of `python scripts/smoke_test.py` (each in its own fresh clean detached `origin/master` `<tmp>` worktree against a newly created link-free randomly named system-temp vault copy verified via realpath on both sides and deleted link-free before the next run), `80` of `80` runs pass (`exit_code=0`, `SMOKE_TEST_OK`, `copy_cleanup=DELETED_VERIFIED`), bounding the per-run flake rate below `~3/80` (`~3.75%`) at 95% confidence.

## 2. Gates (copied verbatim from QUEUE.md Q-013 before any run; cannot be changed after code starts)
Write and commit the hypothesis card (buildlog/templates/hypothesis-card.md, as AGENTS.md requires) before any run. The card must copy, verbatim from this task, everything in this paragraph before any run, and none of it may be changed after a run. Do not choose or alter any key or threshold. Pre-registered gate, defined before any run: a run is a pass only if its exit code is 0, `SMOKE_TEST_OK` is printed, and copy_cleanup is DELETED_VERIFIED. pass_count is reported as in Q-007: 30/30 whenever `SMOKE_TEST_OK` is printed (the script calls 30 `test_*` functions from `main()` and prints nothing but the token; the task author counted 30 at ebc0902; if the count differs at run time, record it). "Supported" means 80 of 80 runs pass. Report failures/80; if there are 0 failures, state the rule-of-three 95% upper bound (3/80, about 3.75% per run), which bounds the flake rate but does not prove it is zero. Per-run wall time (end minus start, 1-second resolution) is recorded but not gated and not compared with anything. Exclusion rule, stated in the card before any run: no run may be excluded or replaced. A failed run (non-zero exit, or `SMOKE_TEST_OK` absent) is kept in the 80 and its exit code and failure kind recorded (no traceback text, no paths), its copy is still cleaned up under the guards below, and the remaining runs continue. A worktree that cannot be created clean, a symlink/junction/reparse-point/hardlink in the source, or any refused path guard or refused copy cleanup stops the task (STATUS BLOCKED) and is reported as INCONCLUSIVE.

- Measure: `python scripts/smoke_test.py` (`80` runs in fresh clean detached `origin/master` `<tmp>` worktrees, each on a fresh link-free system-temp vault copy; `dataset_hash: NONE` — vault paths, filenames, and contents omitted per Q-013).
- Sample-size note (`H5`): `0` failures in `80` runs gives a rule-of-three 95% upper bound of `3/80` (`3.75%` per run); showing `<1%` would require `299+` clean runs.

## 3. Smallest change that tests it
Add this card, counts-only summary `buildlog/measurements/smoke-test-flake-2026-12-03.txt` (`80` run lines + provenance header, zero paths or vault data), one ledger entry + `LEDGER.md`, and mark `Q-013 DONE <PR>` in `buildlog/QUEUE.md` (zero code or allowlist edits).

## 4. How it could fool us
- Comparing unresolved paths when checking vault-copy separation (`DE-18` — prevented by Win32 `GetFinalPathNameByHandleW` resolution on both sides plus `FILE_FLAG_OPEN_REPARSE_POINT` and `NumberOfLinks > 1` checks).
- Committing raw stdout/stderr or vault paths (prevented by recording counts and tokens only).

## 5. Kill condition
Unclean worktree, source link/reparse/hardlink, refused path guard, or refused copy cleanup -> stop immediately (`STATUS BLOCKED`) and report runs so far as `INCONCLUSIVE`.

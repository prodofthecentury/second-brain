# Hypothesis card (one page max; write it BEFORE any code)

- Card id: H-20261203-q014-smoke-coldwarm
- Author bot: Antigravity (laptop queue worker)
- Area: laptop
- Prior attempts checked: `python buildlog/tools/buildlog.py search smoke_test` -> L-0031, L-0032, L-0053, L-0057 (plus Q-013 flake-bound PR #52, independent and not pooled); dead-ends checked: DE-17 (never run against live vault), DE-18 (resolve symlinks/junctions on both sides before comparing paths).

## 1. Hypothesis (one sentence)
Across 30 runs of `python scripts/smoke_test.py` on fresh temporary vault copies (5 fresh clean detached `origin/master` worktrees x 6 consecutive runs per worktree), all 30 runs pass (`exit_code=0`, `SMOKE_TEST_OK`, `copy_cleanup=DELETED_VERIFIED`), the warm median wall time is at least 5 seconds, and first-run (cold, position 1) vs repeat-run (warm, positions 2–6) wall time satisfies `COLD <= 0.20`.

## 2. Gates (fixed now, copied verbatim from Q-014; cannot be changed after any run)
Write and commit the hypothesis card (buildlog/templates/hypothesis-card.md, as AGENTS.md requires) before any run. The card must copy, verbatim from this task, everything in this paragraph before any run, and none of it may be changed after a run. Do not choose or alter any key or threshold. Pre-registered gate: a run passes only if its exit code is 0, `SMOKE_TEST_OK` is printed, and copy_cleanup is DELETED_VERIFIED. Wall time of a run is its ISO end minus its ISO start (1-second resolution, covering the command only, not the copy or cleanup). Pre-registered threshold: COLD = |median wall(the 5 position-1 runs) - median wall(the 25 position-2-to-6 runs)| / median wall(the 25 position-2-to-6 runs) is at or under 0.20. If the warm median is under 5 seconds, 1-second resolution is too coarse for this test: state that, and report INCONCLUSIVE instead of Supported. "Supported" means all 30 runs pass and COLD holds. Exclusion rule, stated in the card before any run: no run may be excluded or replaced. A failed run (non-zero exit, or `SMOKE_TEST_OK` absent) is kept and its exit code and failure kind recorded (no traceback text, no paths), its copy is still cleaned up under the guards below, and the remaining runs continue. A worktree that cannot be created clean, a symlink/junction/reparse-point/hardlink in the source, or any refused path guard or refused copy cleanup stops the task (STATUS BLOCKED) and is reported as INCONCLUSIVE.

- Exact command: `python scripts/smoke_test.py` (no extra arguments; run 6 consecutive times inside each of 5 clean detached `origin/master` worktrees `<tmp>`, each of the 30 runs with `BRAIN_VAULT_DIR` set to its own newly created link-free system-temp vault copy deleted before the next run).
- Dataset hash: `NONE` (30 fresh link-free temporary vault copies; `sha256sum`/`certutil`/`Get-FileHash` not on allowlist; zero vault data, filenames, or paths committed).
- Sample-size note: `n = 5` cold runs (position 1) vs `n = 25` warm runs (positions 2–6), total `30` runs (`0/30` failures only bounds per-run error rate below `~3/30 = 10%` at 95% confidence; 1-second integer timestamp resolution requires warm median `>= 5s` to resolve a 20% threshold).

## 3. Smallest change that tests it
Commit this card (`buildlog/cards/H-20261203-q014-smoke-coldwarm.md`), then counts-only summary `buildlog/measurements/smoke-test-coldwarm-2026-12-03.txt`, plus ledger entry and `buildlog/QUEUE.md` status mark. Zero source code edits.

## 4. How it could fool us
Including vault copy or cleanup time inside `start_timestamp_iso`..`end_timestamp_iso` (prevented by recording ISO timestamps strictly around `python scripts/smoke_test.py`); 1-second timestamp quantization masking or inflating `COLD` when warm median `< 5s` (handled by the pre-registered `< 5s -> INCONCLUSIVE` rule); reusing the same vault copy across positions (prevented by making and deleting a fresh copy per run).

## 5. Kill condition
Exclusion rule, stated in the card before any run: no run may be excluded or replaced. A failed run (non-zero exit, or `SMOKE_TEST_OK` absent) is kept and its exit code and failure kind recorded (no traceback text, no paths), its copy is still cleaned up under the guards below, and the remaining runs continue. A worktree that cannot be created clean, a symlink/junction/reparse-point/hardlink in the source, or any refused path guard or refused copy cleanup stops the task (STATUS BLOCKED) and is reported as INCONCLUSIVE.

## 6. Result
Q-014 Try 1 is the result: Not-supported, 0/30, all EXIT_1, from a harness PATH error (global python, not the repo .venv). RESULT: INCONCLUSIVE. claim_status: UNVERIFIED. [UNVERIFIED]
The 30 Try 1 lines in `buildlog/measurements/smoke-test-coldwarm-2026-12-03.txt`, restored from commit 930bb91, are the Q-014 result.
The later block in that file is labelled `exploratory re-run outside Q-014, does not count`. It does not feed this result.
The rerun is queued as Q-023 in PR #55 (https://github.com/prodofthecentury/second-brain/pull/55).

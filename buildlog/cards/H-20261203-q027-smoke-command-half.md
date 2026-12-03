# Hypothesis card (one page max; write it BEFORE any run)

- Card id: H-20261203-q027-smoke-command-half
- Author bot: pre-registered before the laptop run
- Area: laptop
- Prior attempts checked: `buildlog.py search` smoke command wall and cold warm. L-0062 records command wall and does not compare it. L-0065 is position-1 versus positions 2-6 and retries only as Q-023. Q-024 gates cycle_s, not command_s. This card does not compute COLD and does not pool those files. Dead-ends checked: DE-17.

## 1. Hypothesis (one sentence)
On 220 fresh vault copies, the median command wall of runs 181-220 shifts by no more than 20 percent from the median command wall of runs 1-40, at 1-second resolution.

## 2. Gates (fixed now; cannot be changed after run 1)
- Exact command: `python scripts/smoke_test.py` with no extra arguments. Allowlist line 53, the line that begins with that command once its leading indent is removed. `BRAIN_VAULT_DIR` is a fresh vault copy (line 54).
- n = 220 fresh worktrees, or fewer if the 60-minute stop fires. command_s is command end minus command start, whole seconds. FIRST is runs 1-40. LAST is runs 181-220. Median of 40 is (v20 + v21) / 2 after sorting. DRIFT = |median(LAST) - median(FIRST)| / median(FIRST).
- Pass (Supported): n is 220, both medians are at least 5, median(FIRST) is not 0, and DRIFT <= 0.20. This is no shift above 20 percent. It does not mean the windows are the same population.
- Fail (Not-supported): n is 220, the resolution check passes, and DRIFT > 0.20.
- Inconclusive: n is not 220, or either median is under 5, or median(FIRST) is 0. Still write failed_runs=N with run numbers. A failed smoke run stays in its window and does not decide DRIFT.
- Estimate: Q-013 file `buildlog/measurements/smoke-test-flake-2026-12-03.txt` spans 1025 seconds for 80 runs (12.8125 s each). 220/80 × 1025 = 2818.75 s, about 47 minutes. ESTIMATED. Command walls in that file are 4 to 6 seconds, median 5. That split is NOT this sample. The 220-runs-in-60-min figure is UNVERIFIED.

## 3. Smallest change that tests it
This card, then one counts-only summary. No source edits.

## 4. How it could fool us
Dropping a slow run, or treating a smoke failure as the drift verdict.

## 5. Kill condition
Stop rule: If the pre-flight does not pass, write STATUS BLOCKED not-run, do zero runs, and do not mark the task FAILED. Do not retry the pre-flight on the global interpreter. If wall-clock from the ISO start of run 1 reaches 60 minutes, finish the run already started and do not start another. If a worktree cannot be created clean, the source contains a symlink, junction, reparse point, or hardlink, or any path guard or copy cleanup is refused, stop at once, write STATUS BLOCKED, make no further copies and no further runs, and report the runs so far as INCONCLUSIVE.
No-replace rule: No run may be excluded or replaced. Failures are kept. Do not drop a failed run and start again. Do not change PATH and replace the sequence.
The 220-runs-in-60-min figure is UNVERIFIED.
BLOCKED until PR #66 (the code guard that makes smoke_test refuse unless its resolved BRAIN_DIR is inside the fresh temp copy) is merged to master.
If the task-runner starts a fresh shell per call, so BRAIN_VAULT_DIR cannot be set in the same process that runs `python scripts/smoke_test.py`, write STATUS BLOCKED not-run and do zero runs.
Any copy_cleanup result other than DELETED_VERIFIED stops the sitting at once, and that run is kept as a failed run (never replaced).
If all runs failed, the result is INCONCLUSIVE.

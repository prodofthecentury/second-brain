# Hypothesis card (one page max; write it BEFORE any run)

- Card id: H-20261203-q030-smoke-cleanup-half
- Author bot: pre-registered before the laptop run
- Area: laptop
- Prior attempts checked: copy-cleanup search. No prior task gates cleanup_s across a sitting. Q-024 gates cycle_s. This card does not. Dead-ends checked: DE-17.

## 1. Hypothesis (one sentence)
On 220 fresh vault copies, the median cleanup span of runs 181-220 shifts by no more than 20 percent from the median cleanup span of runs 1-40.

## 2. Gates (fixed now; cannot be changed after run 1)
- Exact command: `python scripts/smoke_test.py`, allowlist line 53. n = 220 or the 60-minute stop.
- cleanup_s = cleanup_end minus command_end, whole seconds. FIRST runs 1-40. LAST runs 181-220. DRIFT as in Q-027.
- Pass (Supported): n is 220, both medians are at least 5, and DRIFT <= 0.20. Not a claim that the windows are one population.
- Fail (Not-supported): n is 220, medians are at least 5, and DRIFT > 0.20.
- Inconclusive: n is not 220, or either median is under 5. Cleanup spans in prior files are NOT MEASURED. Sitting length is ESTIMATED: 220/80 × 1025 s = 2818.75 s, about 47 minutes. The 220-runs-in-60-min figure is UNVERIFIED.
- failed_runs=N is separate and does not decide DRIFT.

## 3. Smallest change that tests it
This card, then one counts-only summary. No source edits.

## 4. How it could fool us
Including the next worktree's git time in cleanup_s. cleanup_s ends when cleanup reaches DELETED_VERIFIED or the refusal decision.

## 5. Kill condition
Stop rule: If the pre-flight does not pass, write STATUS BLOCKED not-run, do zero runs, and do not mark the task FAILED. Do not retry the pre-flight on the global interpreter. If wall-clock from the ISO start of run 1 reaches 60 minutes, finish the run already started and do not start another. If a worktree cannot be created clean, the source contains a symlink, junction, reparse point, or hardlink, or any path guard or copy cleanup is refused, stop at once, write STATUS BLOCKED, make no further copies and no further runs, and report the runs so far as INCONCLUSIVE.
No-replace rule: No run may be excluded or replaced. Failures are kept. Do not drop a failed run and start again. Do not change PATH and replace the sequence.
The 220-runs-in-60-min figure is UNVERIFIED.
BLOCKED until PR #66 (the code guard that makes smoke_test refuse unless its resolved BRAIN_DIR is inside the fresh temp copy) is merged to master.
If the task-runner starts a fresh shell per call, so BRAIN_VAULT_DIR cannot be set in the same process that runs `python scripts/smoke_test.py`, write STATUS BLOCKED not-run and do zero runs.
Any copy_cleanup result other than DELETED_VERIFIED stops the sitting at once, and that run is kept as a failed run (never replaced).
If all runs failed, the result is INCONCLUSIVE.

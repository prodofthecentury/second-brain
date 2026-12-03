# Hypothesis card (one page max; write it BEFORE any run)

- Card id: H-20261203-q028-smoke-copy-vs-cleanup
- Author bot: pre-registered before the laptop run
- Area: laptop
- Prior attempts checked: `buildlog.py search` copy cleanup. Prior smoke tasks record command wall or a combined cycle. None gates copy_s against cleanup_s. Dead-ends checked: DE-17.

## 1. Hypothesis (one sentence)
On 220 fresh vault copies, the median whole-second copy span is strictly greater than the median whole-second cleanup span, so a later sitting budgets the copy.

## 2. Gates (fixed now; cannot be changed after run 1)
- Exact command: `python scripts/smoke_test.py`, allowlist line 53. `BRAIN_VAULT_DIR` is a fresh vault copy.
- n = 220, or fewer if the 60-minute stop fires. copy_s = command_start minus copy_start. cleanup_s = cleanup_end minus command_end. Both whole seconds.
- Pass (COPY_LARGER): n is 220 and median(copy_s) > median(cleanup_s).
- Fail (CLEANUP_LARGER): n is 220 and median(cleanup_s) > median(copy_s).
- Inconclusive: n is not 220, the medians are equal, or either median is 0. failed_runs=N is reported and does not choose the outcome. A failed run's spans stay in the medians.
- The copy-versus-cleanup split is NOT MEASURED in prior files. Sitting length is ESTIMATED from Q-013: 220/80 × 1025 s = 2818.75 s, about 47 minutes. The 220-runs-in-60-min figure is UNVERIFIED.

## 3. Smallest change that tests it
This card, then one counts-only summary. No source edits.

## 4. How it could fool us
Folding git worktree time into copy_s. copy_s starts at the recursive copy and ends at the command start.

## 5. Kill condition
Stop rule: If the pre-flight does not pass, write STATUS BLOCKED not-run, do zero runs, and do not mark the task FAILED. Do not retry the pre-flight on the global interpreter. If wall-clock from the ISO start of run 1 reaches 60 minutes, finish the run already started and do not start another. If a worktree cannot be created clean, the source contains a symlink, junction, reparse point, or hardlink, or any path guard or copy cleanup is refused, stop at once, write STATUS BLOCKED, make no further copies and no further runs, and report the runs so far as INCONCLUSIVE.
No-replace rule: No run may be excluded or replaced. Failures are kept. Do not drop a failed run and start again. Do not change PATH and replace the sequence.
The 220-runs-in-60-min figure is UNVERIFIED.
BLOCKED until PR #66 (the code guard that makes smoke_test refuse unless its resolved BRAIN_DIR is inside the fresh temp copy) is merged to master.
If the task-runner starts a fresh shell per call, so BRAIN_VAULT_DIR cannot be set in the same process that runs `python scripts/smoke_test.py`, write STATUS BLOCKED not-run and do zero runs.
Any copy_cleanup result other than DELETED_VERIFIED stops the sitting at once, and that run is kept as a failed run (never replaced).
If all runs failed, the result is INCONCLUSIVE.

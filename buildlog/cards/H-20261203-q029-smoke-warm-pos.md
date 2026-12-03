# Hypothesis card (one page max; write it BEFORE any run)

- Card id: H-20261203-q029-smoke-warm-pos
- Author bot: pre-registered before the laptop run
- Area: laptop
- Prior attempts checked: L-0065 retries only as Q-023 and compares position 1 with positions 2-6. This card does not compute that COLD ratio and does not read Q-023. Dead-ends checked: DE-17.

## 1. Hypothesis (one sentence)
Across 36 worktrees, the median command wall at position 6 shifts by no more than 20 percent from the median command wall at position 2.

## 2. Gates (fixed now; cannot be changed after run 1)
- Exact command: `python scripts/smoke_test.py`, allowlist line 53, six times in one detached worktree, each on its own fresh vault copy. 36 worktrees, 216 runs, or fewer if the 60-minute stop fires.
- WARM = |median(36 position-6 command_s) - median(36 position-2 command_s)| / median(position-2). Median of 36 is (v18 + v19) / 2.
- Pass (Supported): all 36 worktrees finish 6 runs, both medians are at least 5, and WARM <= 0.20. This is no shift above 20 percent between those two positions. It is not a cold-start result.
- Fail (Not-supported): the sample is complete, medians are at least 5, and WARM > 0.20.
- Inconclusive: fewer than 36 worktrees, or either median is under 5. failed_runs=N does not decide WARM.
- Estimate: 216/80 × 1025 s = 2767.5 s, about 46 minutes, from the Q-013 span. ESTIMATED. The 220-runs-in-60-min figure is UNVERIFIED.

## 3. Smallest change that tests it
This card, then one counts-only summary. No source edits.

## 4. How it could fool us
Putting position 1 into either median.

## 5. Kill condition
Stop rule: If the pre-flight does not pass, write STATUS BLOCKED not-run, do zero runs, and do not mark the task FAILED. Do not retry the pre-flight on the global interpreter. If wall-clock from the ISO start of run 1 reaches 60 minutes, finish the run already started and do not start another. If a worktree cannot be created clean, the source contains a symlink, junction, reparse point, or hardlink, or any path guard or copy cleanup is refused, stop at once, write STATUS BLOCKED, make no further copies and no further runs, and report the runs so far as INCONCLUSIVE.
No-replace rule: No run may be excluded or replaced. Failures are kept. Do not drop a failed run and start again. Do not change PATH and replace the sequence.
The 220-runs-in-60-min figure is UNVERIFIED.
BLOCKED until PR #66 (the code guard that makes smoke_test refuse unless its resolved BRAIN_DIR is inside the fresh temp copy) is merged to master.
If the task-runner starts a fresh shell per call, so BRAIN_VAULT_DIR cannot be set in the same process that runs `python scripts/smoke_test.py`, write STATUS BLOCKED not-run and do zero runs.
Any copy_cleanup result other than DELETED_VERIFIED stops the sitting at once, and that run is kept as a failed run (never replaced).
If all runs failed, the result is INCONCLUSIVE.
For each of 36 worktrees: `git fetch origin master`, `git worktree add --detach <tmp> origin/master`, run the command six times inside `<tmp>` (each on its own fresh vault copy), then `git worktree remove <tmp>`. The only time stop is the Stop rule: when wall-clock from the ISO start of run 1 reaches 60 minutes, finish the run already started and do not start another run, and do not start another worktree.

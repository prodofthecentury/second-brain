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
- Inconclusive: n is not 220, or either median is under 5. Cleanup spans in prior files are NOT MEASURED. Sitting length is ESTIMATED: 220/80 × 1025 s = 2818.75 s, about 47 minutes.
- failed_runs=N is separate and does not decide DRIFT.

## 3. Smallest change that tests it
This card, then one counts-only summary. No source edits.

## 4. How it could fool us
Including the next worktree's git time in cleanup_s. cleanup_s ends when cleanup reaches DELETED_VERIFIED or the refusal decision.

## 5. Kill condition
Stop rule and no-replace rule from Q-030 only. No fix-rounds clause.

# Hypothesis card (one page max; write it BEFORE any run)

- Card id: H-20261203-q031-smoke-command-spread
- Author bot: pre-registered before the laptop run
- Area: laptop
- Prior attempts checked: Q-013 command walls in the committed file are 4, 5, and 6 seconds (n=80, median 5). That file is not this sample. L-0058's spread gate is the speed-benchmark keys, not this command. Dead-ends checked: DE-17. This does not retry L-0058.

## 1. Hypothesis (one sentence)
On 220 fresh vault copies, (max command_s - min command_s) / min command_s is at or under 0.20, so one command wall can stand for the sitting at 1-second resolution.

## 2. Gates (fixed now; cannot be changed after run 1)
- Exact command: `python scripts/smoke_test.py`, allowlist line 53. n = 220 or the 60-minute stop.
- SPREAD = (max command_s - min command_s) / min command_s over all 220 command_s values. Median is (v110 + v111) / 2.
- Pass (Supported): n is 220, median command_s is at least 5, min is not 0, and SPREAD <= 0.20.
- Fail (Not-supported): n is 220, median is at least 5, and SPREAD > 0.20.
- Inconclusive: n is not 220, median is under 5, or min is 0. failed_runs=N does not decide SPREAD. This is not a half-split and not COLD.
- Estimate: 220/80 × 1025 s = 2818.75 s, about 47 minutes, from the Q-013 span. ESTIMATED.

## 3. Smallest change that tests it
This card, then one counts-only summary. No source edits.

## 4. How it could fool us
Dropping the min or the max.

## 5. Kill condition
Stop rule and no-replace rule from Q-031 only. No fix-rounds clause.

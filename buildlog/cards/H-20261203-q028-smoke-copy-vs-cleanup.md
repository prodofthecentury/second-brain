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
- The copy-versus-cleanup split is NOT MEASURED in prior files. Sitting length is ESTIMATED from Q-013: 220/80 × 1025 s = 2818.75 s, about 47 minutes.

## 3. Smallest change that tests it
This card, then one counts-only summary. No source edits.

## 4. How it could fool us
Folding git worktree time into copy_s. copy_s starts at the recursive copy and ends at the command start.

## 5. Kill condition
Stop rule and no-replace rule from Q-028 only. No fix-rounds clause.
